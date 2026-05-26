"""Tests for OTAService.retrain_and_deploy / rollback_to_previous early guards.

Guards exercised:
- OTA_FAIL blocked (H4)
- Concurrent deployment blocked (H5)
- Retrain cooldown
- public_base_url fallback to api_base_url

These are the early-return paths that DO NOT spawn the worker thread, so they
can be unit-tested with a tmp registry directory.
"""

from __future__ import annotations

import importlib
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest


@pytest.fixture
def ota_with_tmp_registry(tmp_path: Path, monkeypatch):
    """Spin up OTAService with isolated registry. Returns (svc, registry, module)."""
    monkeypatch.setenv("OTA_TOKEN_SECRET", "unit-test")
    monkeypatch.setenv("OTA_FIRMWARE_DIR", str(tmp_path))
    monkeypatch.setenv("RETRAIN_COOLDOWN_SEC", "0")
    for mod_name in [m for m in sys.modules if m.startswith(("services.ota_service", "config.config"))]:
        del sys.modules[mod_name]
    ota_module = importlib.import_module("services.ota_service")
    svc = ota_module.OTAService(mqtt_server=object(), api_base_url="http://test:5000/")
    return svc, ota_module.registry, ota_module


class TestOTAFailGuard:
    def test_ota_fail_state_blocks_retrain(self, ota_with_tmp_registry):
        svc, registry, _ = ota_with_tmp_registry
        registry.update_device("dev01", status="OTA_FAIL")
        result = svc.retrain_and_deploy("dev01")
        assert result["ok"] is False
        assert result["error_code"] == "OTA_FAIL_BLOCKED"
        assert "OTA_FAIL" in result["error"]

    def test_idle_device_passes_ota_fail_guard(self, ota_with_tmp_registry):
        svc, registry, _ = ota_with_tmp_registry
        registry.update_device("dev01", status="IDLE")
        # Without a real worker thread the call still returns ok=True synchronously.
        result = svc.retrain_and_deploy("dev01")
        # Either ok=True (deployment_id returned) or some other code, but must NOT be OTA_FAIL_BLOCKED.
        assert result.get("error_code") != "OTA_FAIL_BLOCKED"


class TestConcurrentDeploymentGuard:
    def test_active_deployment_blocks_new_retrain(self, ota_with_tmp_registry):
        svc, registry, _ = ota_with_tmp_registry
        registry.update_device("dev01", status="IDLE")
        registry.create_deployment("dep_active", "dev01", None)
        # `dep_active` is in TRAINING state → counts as active.
        result = svc.retrain_and_deploy("dev01")
        assert result["ok"] is False
        assert result["error_code"] == "CONCURRENT_DEPLOYMENT"

    def test_completed_deployment_does_not_block(self, ota_with_tmp_registry):
        svc, registry, _ = ota_with_tmp_registry
        registry.update_device("dev01", status="IDLE")
        registry.create_deployment("dep_done", "dev01", None)
        registry.update_deployment("dep_done", state="SUCCESS")
        result = svc.retrain_and_deploy("dev01")
        assert result.get("error_code") != "CONCURRENT_DEPLOYMENT"


class TestRetrainCooldown:
    def test_within_cooldown_window_blocks(self, ota_with_tmp_registry, monkeypatch):
        svc, registry, ota_module = ota_with_tmp_registry
        # Patch the module-level Config to enable cooldown.
        monkeypatch.setattr(ota_module.Config, "RETRAIN_COOLDOWN_SEC", 3600, raising=False)
        registry.update_device(
            "dev01",
            status="IDLE",
            last_trained_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        )
        result = svc.retrain_and_deploy("dev01")
        assert result["ok"] is False
        assert result["error_code"] == "RETRAIN_COOLDOWN"
        assert result["cooldown_remaining_sec"] > 0

    def test_zero_cooldown_never_blocks(self, ota_with_tmp_registry):
        svc, registry, _ = ota_with_tmp_registry
        registry.update_device(
            "dev01",
            status="IDLE",
            last_trained_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        )
        result = svc.retrain_and_deploy("dev01")
        assert result.get("error_code") != "RETRAIN_COOLDOWN"


class TestPublicBaseUrlFallback:
    def test_fallback_uses_api_base_url_when_no_explicit_param(self, ota_with_tmp_registry, monkeypatch):
        """When public_base_url is None, the worker should see api_base_url.

        We can't observe the worker directly, but we can intercept the thread
        launch and capture the args.
        """
        svc, registry, ota_module = ota_with_tmp_registry
        registry.update_device("dev01", status="IDLE")

        captured = {}
        original_thread = ota_module.threading.Thread

        class FakeThread:
            def __init__(self, target, args, daemon=True, name=None):
                captured["args"] = args
                captured["name"] = name
            def start(self):
                pass

        monkeypatch.setattr(ota_module.threading, "Thread", FakeThread)
        result = svc.retrain_and_deploy("dev01", public_base_url=None)
        assert result["ok"] is True
        # args = (device_id, deployment_id, public_base_url, history_limit, use_sample_data)
        assert captured["args"][2] == "http://test:5000"  # api_base_url with trailing slash stripped

    def test_explicit_public_base_url_overrides_api_base_url(self, ota_with_tmp_registry, monkeypatch):
        svc, registry, ota_module = ota_with_tmp_registry
        registry.update_device("dev01", status="IDLE")

        captured = {}
        class FakeThread:
            def __init__(self, target, args, daemon=True, name=None):
                captured["args"] = args
            def start(self):
                pass
        monkeypatch.setattr(ota_module.threading, "Thread", FakeThread)
        svc.retrain_and_deploy("dev01", public_base_url="http://override:9999/")
        assert captured["args"][2] == "http://override:9999"
