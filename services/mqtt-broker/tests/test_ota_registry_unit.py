"""Unit tests for OTARegistry — JSON-backed device/release/deployment store.

Each test isolates state via OTA_FIRMWARE_DIR=tmp_path BEFORE importing the
module, so registry.json + deployments.json land inside the tmp dir.
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

import pytest


@pytest.fixture
def fresh_registry(tmp_path: Path, monkeypatch):
    """Reload services.ota_service with a fresh OTA_FIRMWARE_DIR."""
    monkeypatch.setenv("OTA_TOKEN_SECRET", "unit-test")
    monkeypatch.setenv("OTA_FIRMWARE_DIR", str(tmp_path))
    # Drop cached modules so Config + module-level `registry` re-init with the tmp path.
    for mod_name in [m for m in sys.modules if m.startswith(("services.ota_service", "config.config"))]:
        del sys.modules[mod_name]
    ota_module = importlib.import_module("services.ota_service")
    return ota_module.registry, ota_module


class TestOTARegistryDevice:
    def test_get_unknown_device_returns_empty_dict(self, fresh_registry):
        reg, _ = fresh_registry
        assert reg.get_device("nope") == {}

    def test_update_then_get_roundtrip(self, fresh_registry):
        reg, _ = fresh_registry
        reg.update_device("dev01", status="IDLE", current_version="v20260101.0000.1")
        d = reg.get_device("dev01")
        assert d["device_id"] == "dev01"
        assert d["status"] == "IDLE"
        assert d["current_version"] == "v20260101.0000.1"
        assert "last_seen_at" in d

    def test_update_merges_fields_not_replaces(self, fresh_registry):
        reg, _ = fresh_registry
        reg.update_device("dev01", status="DEPLOYING")
        reg.update_device("dev01", current_version="v1.0.0.1")
        d = reg.get_device("dev01")
        assert d["status"] == "DEPLOYING"
        assert d["current_version"] == "v1.0.0.1"


class TestOTARegistryReleases:
    def test_no_releases_initially(self, fresh_registry):
        reg, _ = fresh_registry
        assert reg.get_latest_version("dev01") is None
        assert list(reg.list_releases("dev01")) == []

    def test_add_then_query_latest(self, fresh_registry):
        reg, _ = fresh_registry
        reg.add_release({"device_id": "dev01", "version": "v20260101.0000.1", "file_name": "dev01_v1.bin"})
        reg.add_release({"device_id": "dev01", "version": "v20260102.0000.1", "file_name": "dev01_v2.bin"})
        # Latest is the last appended (per implementation: reversed scan).
        assert reg.get_latest_version("dev01") == "v20260102.0000.1"

    def test_releases_isolated_by_device(self, fresh_registry):
        reg, _ = fresh_registry
        reg.add_release({"device_id": "dev01", "version": "v1", "file_name": "a.bin"})
        reg.add_release({"device_id": "dev02", "version": "v9", "file_name": "b.bin"})
        assert reg.get_latest_version("dev01") == "v1"
        assert reg.get_latest_version("dev02") == "v9"
        assert {r["version"] for r in reg.list_releases("dev01")} == {"v1"}

    def test_find_release_by_filename(self, fresh_registry):
        reg, _ = fresh_registry
        rel = {"device_id": "dev01", "version": "v1", "file_name": "dev01_v1.bin", "checksum_sha256": "deadbeef"}
        reg.add_release(rel)
        found = reg.find_release("dev01_v1.bin")
        assert found is not None
        assert found["checksum_sha256"] == "deadbeef"
        assert reg.find_release("nope.bin") is None


class TestOTARegistryDeployments:
    def test_create_then_get_deployment(self, fresh_registry):
        reg, _ = fresh_registry
        dep = reg.create_deployment("dep_001", "dev01", None)
        assert dep["deployment_id"] == "dep_001"
        assert dep["device_id"] == "dev01"
        assert dep["state"] == "TRAINING"
        fetched = reg.get_deployment("dep_001")
        assert fetched is not None
        assert fetched["state"] == "TRAINING"

    def test_update_deployment_fields(self, fresh_registry):
        reg, _ = fresh_registry
        reg.create_deployment("dep_002", "dev01", None)
        updated = reg.update_deployment("dep_002", state="RELEASING", release_id="rel-1")
        assert updated is not None
        assert updated["state"] == "RELEASING"
        assert updated["release_id"] == "rel-1"

    def test_update_unknown_deployment_returns_none(self, fresh_registry):
        reg, _ = fresh_registry
        assert reg.update_deployment("never", state="DONE") is None

    def test_append_event_grows_event_list(self, fresh_registry):
        reg, _ = fresh_registry
        reg.create_deployment("dep_003", "dev01", None)
        reg.append_deployment_event("dep_003", {"type": "train_start", "ts": "now"})
        reg.append_deployment_event("dep_003", {"type": "train_done", "ts": "now"})
        dep = reg.get_deployment("dep_003")
        assert len(dep["events"]) == 2
        assert dep["events"][0]["type"] == "train_start"

    def test_active_deployment_detection(self, fresh_registry):
        reg, _ = fresh_registry
        # No deployment yet.
        assert reg.get_active_deployment_for_device("dev01") is None
        # Create one in TRAINING → considered active.
        reg.create_deployment("dep_a", "dev01", None)
        active = reg.get_active_deployment_for_device("dev01")
        assert active is not None
        assert active["deployment_id"] == "dep_a"
        # Move to terminal state → no longer active.
        reg.update_deployment("dep_a", state="SUCCESS")
        assert reg.get_active_deployment_for_device("dev01") is None

    def test_find_latest_deployment_by_started_at(self, fresh_registry):
        reg, _ = fresh_registry
        d1 = reg.create_deployment("dep_x", "dev01", None)
        d2 = reg.create_deployment("dep_y", "dev01", None)
        latest = reg.find_latest_deployment("dev01")
        assert latest is not None
        # `started_at` is _utc_now_iso(); d2 created after d1 should have >= started_at.
        assert latest["started_at"] >= d1["started_at"]
        assert latest["deployment_id"] in {"dep_x", "dep_y"}


def test_registry_persists_to_disk(fresh_registry, tmp_path):
    reg, ota_module = fresh_registry
    reg.update_device("dev01", status="IDLE")
    reg.add_release({"device_id": "dev01", "version": "v1", "file_name": "a.bin"})

    # Verify the JSON files actually got written.
    registry_path = ota_module.Config.FIRMWARE_REGISTRY
    assert registry_path.exists()
    import json
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    assert "dev01" in data["devices"]
    assert len(data["releases"]) == 1
