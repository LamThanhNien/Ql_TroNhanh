"""OTA orchestration: train -> build -> release -> notify -> track."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple

from config.config import Config


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _load_json(path: Path, default):
    try:
        if not path.exists():
            return default
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def make_signed_token(device_id: str, filename: str, ttl_sec: Optional[int] = None) -> Tuple[str, int]:
    exp = int(time.time()) + int(ttl_sec if ttl_sec is not None else Config.OTA_TOKEN_TTL_SEC)
    msg = f"{device_id}|{filename}|{exp}".encode("utf-8")
    sig = hmac.new(Config.OTA_TOKEN_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return f"{exp}.{sig}", exp


def verify_signed_token(device_id: str, filename: str, token: str) -> bool:
    if not token or "." not in token:
        return False
    try:
        exp_s, sig = token.split(".", 1)
        exp = int(exp_s)
    except Exception:
        return False
    if exp < int(time.time()):
        return False
    msg = f"{device_id}|{filename}|{exp}".encode("utf-8")
    expected = hmac.new(Config.OTA_TOKEN_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def next_version(now: Optional[datetime] = None, build: int = 1) -> str:
    now = now or datetime.now(timezone.utc)
    return f"v{now.strftime('%Y%m%d.%H%M')}.{int(build)}"


def firmware_filename(device_id: str, version: str) -> str:
    safe_ver = version.replace("/", "_").replace("\\", "_")
    return f"{device_id}_{safe_ver}.bin"


class OTARegistry:
    """JSON-backed registry for firmware releases, devices, deployments."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        Config.FIRMWARE_DIR.mkdir(parents=True, exist_ok=True)

    def _read_registry(self) -> Dict[str, Any]:
        return _load_json(Config.FIRMWARE_REGISTRY, {"devices": {}, "releases": []})

    def _write_registry(self, data: Dict[str, Any]) -> None:
        _save_json(Config.FIRMWARE_REGISTRY, data)

    def _read_deployments(self) -> Dict[str, Any]:
        return _load_json(Config.DEPLOYMENT_REGISTRY, {"deployments": {}})

    def _write_deployments(self, data: Dict[str, Any]) -> None:
        _save_json(Config.DEPLOYMENT_REGISTRY, data)

    # device registry
    def get_device(self, device_id: str) -> Dict[str, Any]:
        with self._lock:
            reg = self._read_registry()
            return dict(reg.get("devices", {}).get(device_id, {}))

    def update_device(self, device_id: str, **fields) -> None:
        with self._lock:
            reg = self._read_registry()
            devices = reg.setdefault("devices", {})
            current = devices.setdefault(device_id, {"device_id": device_id})
            current.update(fields)
            current["last_seen_at"] = _utc_now_iso()
            self._write_registry(reg)

    # releases
    def get_latest_version(self, device_id: str) -> Optional[str]:
        with self._lock:
            reg = self._read_registry()
            for rel in reversed(reg.get("releases", [])):
                if rel.get("device_id") == device_id:
                    return rel.get("version")
        return None

    def add_release(self, release: Dict[str, Any]) -> None:
        with self._lock:
            reg = self._read_registry()
            reg.setdefault("releases", []).append(release)
            self._write_registry(reg)

    def list_releases(self, device_id: Optional[str] = None) -> Iterable[Dict[str, Any]]:
        with self._lock:
            reg = self._read_registry()
        for rel in reg.get("releases", []):
            if device_id is None or rel.get("device_id") == device_id:
                yield rel

    def find_release(self, filename: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            reg = self._read_registry()
        for rel in reg.get("releases", []):
            if rel.get("file_name") == filename:
                return rel
        return None

    # deployments
    def create_deployment(self, deployment_id: str, device_id: str, release_id: Optional[str]) -> Dict[str, Any]:
        with self._lock:
            dep_store = self._read_deployments()
            dep = {
                "deployment_id": deployment_id,
                "device_id": device_id,
                "release_id": release_id,
                "state": "TRAINING",
                "started_at": _utc_now_iso(),
                "finished_at": None,
                "error_message": None,
                "events": [],
            }
            dep_store["deployments"][deployment_id] = dep
            self._write_deployments(dep_store)
            return dep

    def update_deployment(self, deployment_id: str, **fields) -> Optional[Dict[str, Any]]:
        with self._lock:
            dep_store = self._read_deployments()
            dep = dep_store["deployments"].get(deployment_id)
            if not dep:
                return None
            dep.update(fields)
            self._write_deployments(dep_store)
            return dep

    def append_deployment_event(self, deployment_id: str, event: Dict[str, Any]) -> None:
        with self._lock:
            dep_store = self._read_deployments()
            dep = dep_store["deployments"].get(deployment_id)
            if not dep:
                return
            dep.setdefault("events", []).append(event)
            self._write_deployments(dep_store)

    def get_deployment(self, deployment_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            dep_store = self._read_deployments()
        return dep_store["deployments"].get(deployment_id)

    def find_latest_deployment(self, device_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            dep_store = self._read_deployments()
        latest = None
        for dep in dep_store["deployments"].values():
            if dep.get("device_id") != device_id:
                continue
            if latest is None or dep.get("started_at", "") > latest.get("started_at", ""):
                latest = dep
        return latest

    def get_active_deployment_for_device(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Thread-safe check for any active deployment on device_id."""
        _active = {"TRAINING", "BUILDING", "RELEASING", "NOTIFYING", "OTA_IN_PROGRESS", "ROLLING_BACK"}
        with self._lock:
            dep_store = self._read_deployments()
        for dep in dep_store.get("deployments", {}).values():
            if dep.get("device_id") == device_id and dep.get("state") in _active:
                return dep
        return None


registry = OTARegistry()


def _compare_versions(v1: str, v2: str) -> int:
    """Return 1 if v1>v2, -1 if v1<v2, 0 if equal. Numeric per-segment comparison."""
    def _parts(v: str):
        return [int(x) if x.isdigit() else x for x in (v or "").lstrip("v").split(".")]
    a, b = _parts(v1), _parts(v2)
    return (a > b) - (a < b)


class OTAService:
    """Orchestrates retrain + build + release + MQTT notify."""

    def __init__(self, mqtt_server, api_base_url: str) -> None:
        self.mqtt_server = mqtt_server
        self.api_base_url = api_base_url.rstrip("/")

    # ── Public API ─────────────────────────────────────────────────────────

    def retrain_and_deploy(self, device_id: str, public_base_url: Optional[str] = None,
                           history_limit: int = 1000,
                           use_sample_data: bool = False) -> Dict[str, Any]:
        """Start retrain+build+release+OTA in a background thread.

        Returns deployment_id immediately (HTTP 202). The caller should poll
        GET /api/ota/deployments/{deployment_id} to track progress.
        """
        public_base_url = (public_base_url or self.api_base_url).rstrip("/")

        # Guard H4: block if device is in OTA_FAIL state
        device = registry.get_device(device_id)
        device_status = device.get("status", "")
        if device_status == "OTA_FAIL":
            return {
                "ok": False,
                "error_code": "OTA_FAIL_BLOCKED",
                "error": (
                    f"Device {device_id} is in OTA_FAIL state. "
                    f"Call POST /api/devices/{device_id}/reset-status to clear it, "
                    f"or POST /api/devices/{device_id}/rollback to recover."
                ),
                "message": "Deploy blocked: device in OTA_FAIL state",
            }

        # Guard H5: block concurrent deployments for the same device
        active_dep = registry.get_active_deployment_for_device(device_id)
        if active_dep:
            return {
                "ok": False,
                "error_code": "CONCURRENT_DEPLOYMENT",
                "error": (
                    f"Device {device_id} already has an active deployment: "
                    f"{active_dep.get('deployment_id')} (state={active_dep.get('state')})"
                ),
                "message": "Deploy blocked: concurrent deployment in progress",
            }

        # Guard: retrain cooldown (RETRAIN_COOLDOWN_SEC=0 disables)
        cooldown_sec = Config.RETRAIN_COOLDOWN_SEC
        if cooldown_sec > 0:
            last_trained = device.get("last_trained_at")
            if last_trained:
                try:
                    last_dt = datetime.fromisoformat(last_trained.replace("Z", "+00:00"))
                    elapsed = (datetime.now(timezone.utc) - last_dt).total_seconds()
                    if elapsed < cooldown_sec:
                        remaining = int(cooldown_sec - elapsed)
                        return {
                            "ok": False,
                            "error_code": "RETRAIN_COOLDOWN",
                            "error": f"Retrain cooldown: {remaining}s remaining (interval: {cooldown_sec}s)",
                            "cooldown_remaining_sec": remaining,
                            "message": "Retrain blocked by cooldown",
                        }
                except Exception:
                    pass

        deployment_id = f"dep_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        registry.create_deployment(deployment_id, device_id, None)
        registry.update_device(device_id, status="DEPLOYING")

        threading.Thread(
            target=self._pipeline_worker,
            args=(device_id, deployment_id, public_base_url, history_limit, use_sample_data),
            daemon=True,
            name=f"pipeline-{deployment_id}",
        ).start()

        return {
            "ok": True,
            "device_id": device_id,
            "deployment_id": deployment_id,
            "state": "TRAINING",
            "poll_url": f"/api/ota/deployments/{deployment_id}",
            "message": "Pipeline started in background. Poll poll_url for live status.",
        }

    def _pipeline_worker(self, device_id: str, deployment_id: str,
                         public_base_url: str, history_limit: int,
                         use_sample_data: bool = False) -> None:
        """Background thread: train → build → release → MQTT notify."""
        try:
            header_path = self._run_train(device_id, deployment_id, history_limit, use_sample_data)
            registry.update_device(device_id, last_trained_at=_utc_now_iso())

            # Determine version before building so it can be embedded in the binary
            version = self._next_version_for_device(device_id)
            registry.update_deployment(deployment_id, state="BUILDING")

            bin_path = self._run_build_with_retry(
                device_id, deployment_id, header_path, Config.OTA_MAX_RETRIES, version
            )
            registry.update_deployment(deployment_id, state="RELEASING")

            release = self._release_firmware(device_id, version, bin_path)
            registry.update_deployment(deployment_id, state="NOTIFYING", release_id=release["release_id"])

            token, _exp = make_signed_token(device_id, release["file_name"])
            download_path = f"/api/ota/download/{release['file_name']}?token={token}"
            firmware_url = f"{public_base_url}{download_path}"
            print(f"[OTA] device={device_id} firmware_url={firmware_url}", flush=True)

            self._publish_ota_command(device_id, deployment_id, firmware_url, version, release["checksum_sha256"])

            registry.update_deployment(deployment_id, state="OTA_IN_PROGRESS")
            registry.append_deployment_event(deployment_id, {
                "ts": _utc_now_iso(), "phase": "notify", "status": "sent", "version": version,
            })

            threading.Thread(
                target=self._ota_status_watchdog,
                args=(device_id, deployment_id, Config.OTA_STATUS_WAIT_SEC),
                daemon=True,
                name=f"ota-watchdog-{deployment_id}",
            ).start()

        except subprocess.TimeoutExpired as e:
            self._fail_deployment(deployment_id, f"step timeout: {e}")
        except Exception as e:
            self._fail_deployment(deployment_id, f"{type(e).__name__}: {e}")

    def reset_device_status(self, device_id: str) -> Dict[str, Any]:
        """Clear OTA_FAIL / stuck status so new deployments are allowed."""
        device = registry.get_device(device_id)
        if not device:
            return {
                "ok": False,
                "error_code": "DEVICE_NOT_FOUND",
                "error": f"Device {device_id} not found in registry",
            }
        old_status = device.get("status", "UNKNOWN")
        registry.update_device(device_id, status="ONLINE")
        return {
            "ok": True,
            "device_id": device_id,
            "old_status": old_status,
            "new_status": "ONLINE",
            "message": f"Device status reset from {old_status} to ONLINE",
        }

    def rollback_to_previous(self, device_id: str, public_base_url: Optional[str] = None) -> Dict[str, Any]:
        """Rollback device to previous firmware version using re-versioning."""
        public_base_url = (public_base_url or self.api_base_url).rstrip("/")

        # Guard: device must exist
        device = registry.get_device(device_id)
        if not device:
            return {"ok": False, "error_code": "DEVICE_NOT_FOUND",
                    "error": f"Device {device_id} not found",
                    "message": "Rollback failed"}

        # Note: rollback is intentionally allowed in OTA_FAIL state — it IS the recovery action.

        # Guard H5: block concurrent active deployments (but allow rollback after OTA_FAIL)
        active_dep = registry.get_active_deployment_for_device(device_id)
        if active_dep:
            return {"ok": False, "error_code": "CONCURRENT_DEPLOYMENT",
                    "error": f"Device {device_id} already has an active deployment: "
                             f"{active_dep.get('deployment_id')} (state={active_dep.get('state')})",
                    "message": "Rollback blocked: concurrent deployment in progress"}

        # Find previous release
        current_version = device.get("current_version", "")
        releases = sorted(
            [r for r in registry.list_releases(device_id)],
            key=lambda r: r.get("created_at", ""),
            reverse=True,
        )
        previous_release = None
        for rel in releases:
            if _compare_versions(rel["version"], current_version) < 0:
                previous_release = rel
                break

        if not previous_release:
            return {"ok": False, "error_code": "NO_PREVIOUS_VERSION",
                    "error": f"No previous firmware version available for rollback "
                             f"(current={current_version}, releases found={len(releases)})",
                    "message": "Rollback failed: no previous version"}

        # Verify firmware binary exists
        old_firmware_path = Config.FIRMWARE_DIR / previous_release["file_name"]
        if not old_firmware_path.exists():
            return {"ok": False, "error_code": "FIRMWARE_MISSING",
                    "error": f"Firmware binary not found: {previous_release['file_name']}",
                    "message": "Rollback failed: firmware file missing"}

        # Create deployment
        deployment_id = f"rbk_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        registry.create_deployment(deployment_id, device_id, previous_release["release_id"])
        registry.update_deployment(deployment_id, state="ROLLING_BACK")

        try:
            # Re-version: copy old binary with new version
            new_version = self._next_version_for_device(device_id)
            new_filename = firmware_filename(device_id, new_version)
            new_firmware_path = Config.FIRMWARE_DIR / new_filename
            shutil.copy2(old_firmware_path, new_firmware_path)
            checksum = sha256_file(new_firmware_path)

            release = {
                "release_id": f"rel_{uuid.uuid4().hex[:10]}",
                "device_id": device_id,
                "version": new_version,
                "file_name": new_filename,
                "checksum_sha256": checksum,
                "size_bytes": new_firmware_path.stat().st_size,
                "created_at": _utc_now_iso(),
                "created_by": "rollback",
                "original_version": previous_release["version"],
            }
            registry.add_release(release)

            registry.update_deployment(deployment_id, state="NOTIFYING", release_id=release["release_id"])

            # Generate signed download URL
            token, exp = make_signed_token(device_id, new_filename)
            download_path = f"/api/ota/download/{new_filename}?token={token}"
            firmware_url = f"{public_base_url}{download_path}"
            print(f"[OTA-ROLLBACK] device={device_id} firmware_url={firmware_url}", flush=True)

            # Publish OTA command
            self._publish_ota_command(device_id, deployment_id, firmware_url, new_version, checksum)

            registry.update_deployment(deployment_id, state="OTA_IN_PROGRESS")
            registry.append_deployment_event(deployment_id, {
                "ts": _utc_now_iso(), "phase": "rollback", "status": "sent",
                "version": new_version, "original_version": previous_release["version"],
            })

            # Start watchdog
            threading.Thread(
                target=self._ota_status_watchdog,
                args=(device_id, deployment_id, Config.OTA_STATUS_WAIT_SEC),
                daemon=True,
                name=f"ota-watchdog-{deployment_id}",
            ).start()

            return {
                "ok": True,
                "device_id": device_id,
                "rollback_from": current_version,
                "rollback_to": new_version,
                "original_version": previous_release["version"],
                "firmware_url": firmware_url,
                "firmware_path": download_path,
                "checksum": checksum,
                "deployment_id": deployment_id,
                "message": f"Rollback from {current_version} to {new_version} "
                           f"(binary from {previous_release['version']})",
            }
        except Exception as e:
            return self._fail_deployment(deployment_id, f"{type(e).__name__}: {e}")

    def handle_status_message(self, device_id: str, payload: Dict[str, Any]) -> None:
        """Invoked by MQTT server when ota/status arrives."""
        deployment_id = payload.get("deployment_id")
        status = (payload.get("status") or "").lower()
        phase = payload.get("phase")
        version = payload.get("version")
        event = {
            "ts": _utc_now_iso(),
            "phase": phase,
            "status": status,
            "progress": payload.get("progress"),
            "message": payload.get("message"),
            "version": version,
        }
        if deployment_id:
            registry.append_deployment_event(deployment_id, event)
            if status == "success":
                registry.update_deployment(deployment_id, state="OTA_SUCCESS", finished_at=_utc_now_iso())
                if version:
                    registry.update_device(device_id, current_version=version, status="ONLINE")
            elif status == "fail":
                registry.update_deployment(deployment_id, state="OTA_FAIL",
                                           finished_at=_utc_now_iso(),
                                           error_message=payload.get("message"))
                registry.update_device(device_id, status="OTA_FAIL")
        else:
            if version:
                registry.update_device(device_id, current_version=version)

    # ── Steps ──────────────────────────────────────────────────────────────

    def _run_train(self, device_id: str, deployment_id: str, history_limit: int,
                   use_sample_data: bool = False) -> Path:
        svm_dir = Config.SVM_DIR
        out_dir = svm_dir / "esp32_export"
        out_dir.mkdir(parents=True, exist_ok=True)
        log_path = svm_dir / "logs" / f"{deployment_id}_train.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)

        history_limit = max(100, history_limit)

        cmd = [
            sys.executable,
            str(svm_dir / "src" / "train_rule_export.py"),
            "--device-id", device_id,
            "--api-base", self.api_base_url,
            "--history-limit", str(history_limit),
            "--output-dir", str(out_dir),
            "--log-file", str(log_path),
        ]
        if use_sample_data:
            cmd.append("--use-sample-data")

        registry.append_deployment_event(deployment_id, {
            "ts": _utc_now_iso(), "phase": "train", "status": "start",
            "use_sample_data": use_sample_data,
        })
        try:
            subprocess.run(cmd, cwd=str(svm_dir), check=True, timeout=Config.OTA_TRAIN_TIMEOUT_SEC)
        except subprocess.CalledProcessError as exc:
            log_tail = ""
            if log_path.exists():
                lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
                log_tail = "\n".join(lines[-20:])
            raise RuntimeError(
                f"Training script exited with code {exc.returncode}.\n{log_tail}"
            ) from exc

        header = out_dir / "anomaly_rules.h"
        if not header.exists():
            raise RuntimeError("anomaly_rules.h missing after training")
        return header

    def _validate_build_prerequisites(self, project: Path, header_path: Path) -> None:
        """Pre-build validation: check project structure, header file, PlatformIO."""
        if not project.exists():
            raise RuntimeError(f"ESP32 project not found: {project}")

        ino_files = list(project.glob("*.ino"))
        if not ino_files:
            raise RuntimeError(f"No .ino file found in {project}")

        if not header_path.exists() or header_path.stat().st_size == 0:
            raise RuntimeError(f"anomaly_rules.h is missing or empty: {header_path}")

        pio = Config.PIO_PATH or shutil.which("pio") or shutil.which("platformio")
        if not pio:
            raise RuntimeError(
                "PlatformIO CLI (pio) not found in PATH. Install: pip install platformio"
            )

        try:
            result = subprocess.run(
                [pio, "--version"],
                capture_output=True, text=True, timeout=30,
            )
            if result.returncode != 0:
                raise RuntimeError(
                    f"PlatformIO version check failed: {result.stderr.strip()}"
                )
        except FileNotFoundError:
            raise RuntimeError(f"PlatformIO binary not executable: {pio}")

    def _run_build(self, device_id: str, deployment_id: str, header_path: Path,
                   version: str = "") -> Path:
        project = Config.ESP32_PROJECT_DIR

        # Pre-build validation
        self._validate_build_prerequisites(project, header_path)

        # Write firmware_version.h so FIRMWARE_VERSION macro is embedded in the binary
        if version:
            ver_header = project / "firmware_version.h"
            ver_header.write_text(
                f"// Auto-generated by OTA build system — do not edit.\n"
                f"#ifndef FIRMWARE_VERSION\n"
                f'#define FIRMWARE_VERSION "{version}"\n'
                f"#endif\n",
                encoding="utf-8",
            )

        # Backup old header for rollback
        target_header = project / "anomaly_rules.h"
        backup_header = project / "anomaly_rules.h.bak"
        if target_header.exists():
            shutil.copy2(target_header, backup_header)

        # Copy new header
        shutil.copy2(header_path, target_header)

        registry.append_deployment_event(deployment_id, {
            "ts": _utc_now_iso(), "phase": "build", "status": "start",
        })

        pio = Config.PIO_PATH or shutil.which("pio") or shutil.which("platformio")
        log_path = Config.BUILD_LOG_DIR / f"{deployment_id}_build.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            result = subprocess.run(
                [pio, "run"],
                cwd=str(project),
                capture_output=True,
                text=True,
                timeout=Config.OTA_BUILD_TIMEOUT_SEC,
            )

            # Save build log regardless of success/failure
            log_content = f"=== BUILD LOG [{deployment_id}] ===\n"
            log_content += f"Command: pio run\nCWD: {project}\n"
            log_content += f"Exit code: {result.returncode}\n\n"
            if result.stdout:
                log_content += f"--- STDOUT ---\n{result.stdout}\n"
            if result.stderr:
                log_content += f"--- STDERR ---\n{result.stderr}\n"
            log_path.write_text(log_content, encoding="utf-8")

            registry.append_deployment_event(deployment_id, {
                "ts": _utc_now_iso(), "phase": "build", "status": "log_saved",
                "log_file": str(log_path),
            })

            if result.returncode != 0:
                error_lines = (result.stderr or result.stdout or "").strip().split("\n")
                tail_errors = "\n".join(error_lines[-10:])
                raise RuntimeError(
                    f"PlatformIO build failed (exit code {result.returncode}):\n"
                    f"{tail_errors}\n"
                    f"Full log: {log_path}"
                )

        except subprocess.TimeoutExpired:
            raise RuntimeError(
                f"PlatformIO build timeout after {Config.OTA_BUILD_TIMEOUT_SEC}s. "
                f"Check log: {log_path}"
            )

        bin_candidates = list(project.glob(".pio/build/*/firmware.bin"))
        if not bin_candidates:
            raise RuntimeError(
                f"firmware.bin not found after pio run. "
                f"Build may have succeeded but output is missing. Check log: {log_path}"
            )
        bin_candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return bin_candidates[0]

    def _run_build_with_retry(self, device_id: str, deployment_id: str,
                              header_path: Path, max_retries: int,
                              version: str = "") -> Path:
        """Run build step with retry on transient failures."""
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    registry.append_deployment_event(deployment_id, {
                        "ts": _utc_now_iso(), "phase": "build", "status": "retry",
                        "attempt": attempt + 1,
                        "max_attempts": max_retries + 1,
                    })
                    backoff = min(30, 5 * attempt)
                    time.sleep(backoff)

                return self._run_build(device_id, deployment_id, header_path, version)

            except RuntimeError as e:
                last_error = e
                error_msg = str(e)

                # Non-transient errors: do not retry
                non_transient_keywords = [
                    "not found in PATH",
                    "No .ino file found",
                    "ESP32 project not found",
                    "anomaly_rules.h is missing",
                    "not executable",
                ]
                if any(kw in error_msg for kw in non_transient_keywords):
                    raise

                registry.append_deployment_event(deployment_id, {
                    "ts": _utc_now_iso(), "phase": "build", "status": "failed",
                    "attempt": attempt + 1,
                    "error": error_msg[:500],
                })

                if attempt == max_retries:
                    raise RuntimeError(
                        f"Build failed after {max_retries + 1} attempts. "
                        f"Last error: {error_msg}"
                    ) from last_error

    def _next_version_for_device(self, device_id: str) -> str:
        prev = registry.get_latest_version(device_id)
        build = 1
        candidate = next_version(build=build)
        while prev and _compare_versions(candidate, prev) <= 0:
            build += 1
            if build > 9999:
                raise RuntimeError(
                    f"Version counter overflow for {device_id} — reset releases or check clock"
                )
            candidate = next_version(build=build)
        return candidate

    def _release_firmware(self, device_id: str, version: str, bin_path: Path) -> Dict[str, Any]:
        Config.FIRMWARE_DIR.mkdir(parents=True, exist_ok=True)
        filename = firmware_filename(device_id, version)
        dest = Config.FIRMWARE_DIR / filename
        shutil.copy2(bin_path, dest)
        checksum = sha256_file(dest)
        release = {
            "release_id": f"rel_{uuid.uuid4().hex[:10]}",
            "device_id": device_id,
            "version": version,
            "file_name": filename,
            "checksum_sha256": checksum,
            "size_bytes": dest.stat().st_size,
            "created_at": _utc_now_iso(),
            "created_by": "ota_service",
        }
        registry.add_release(release)
        return release

    def _publish_ota_command(self, device_id: str, deployment_id: str,
                             url: str, version: str, checksum: str) -> None:
        if not self.mqtt_server:
            raise RuntimeError("MQTT server not available")
        topic = f"device/{device_id}/ota/command"
        payload = json.dumps({
            "cmd": "update",
            "deployment_id": deployment_id,
            "url": url,
            "version": version,
            "checksum": checksum,
        }, separators=(",", ":"))
        ok = self.mqtt_server.publish_to_device(device_id, topic, payload)
        if not ok:
            raise RuntimeError(f"Failed to publish OTA command to {device_id}")

    def _fail_deployment(self, deployment_id: str, error: str) -> Dict[str, Any]:
        registry.update_deployment(deployment_id, state="OTA_FAIL",
                                   finished_at=_utc_now_iso(), error_message=error)
        dep = registry.get_deployment(deployment_id) or {}
        did = dep.get("device_id")
        if did:
            registry.update_device(did, status="OTA_FAIL")
        return {
            "ok": False,
            "deployment_id": deployment_id,
            "error": error,
            "message": "Retrain/deploy failed",
        }

    def _ota_status_watchdog(self, device_id: str, deployment_id: str, timeout_sec: int) -> None:
        """Background thread: wait for ESP32 OTA status, fail deployment on timeout."""
        deadline = time.time() + timeout_sec
        poll_interval = 5  # Check every 5 seconds

        while time.time() < deadline:
            time.sleep(poll_interval)
            dep = registry.get_deployment(deployment_id)
            if not dep:
                return  # Deployment removed externally
            state = dep.get("state", "")
            if state in ("OTA_SUCCESS", "OTA_FAIL"):
                return  # Terminal state reached, watchdog done

        # Timeout reached — deployment still stuck in OTA_IN_PROGRESS
        dep = registry.get_deployment(deployment_id)
        if dep and dep.get("state") == "OTA_IN_PROGRESS":
            registry.update_deployment(
                deployment_id,
                state="OTA_FAIL",
                finished_at=_utc_now_iso(),
                error_message=f"OTA status timeout: no response from {device_id} within {timeout_sec}s",
            )
            registry.update_device(device_id, status="OTA_FAIL")
            registry.append_deployment_event(deployment_id, {
                "ts": _utc_now_iso(), "phase": "ota", "status": "timeout",
                "message": f"No OTA status received within {timeout_sec}s",
            })
