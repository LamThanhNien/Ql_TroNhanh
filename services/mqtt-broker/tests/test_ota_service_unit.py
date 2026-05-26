"""Unit tests for OTA service pure helpers + class init.

Targets the changes in routes.py / run.py / ota_service.py that introduced
the `OTA_PUBLIC_BASE` env override and the `api_base_url` fallback chain.
"""

from __future__ import annotations

import hashlib
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

# Conftest puts backend/ on sys.path. config.config requires OTA_TOKEN_SECRET — set before import.
os.environ.setdefault("OTA_TOKEN_SECRET", "unit-test-secret-please-do-not-use-in-prod")

from services.ota_service import (  # noqa: E402
    OTAService,
    _compare_versions,
    firmware_filename,
    make_signed_token,
    next_version,
    sha256_file,
    verify_signed_token,
)


# ─── Token signing roundtrip ────────────────────────────────────────────────

class TestSignedToken:
    def test_token_roundtrip_verifies(self):
        token, exp = make_signed_token("dev01", "fw.bin", ttl_sec=300)
        assert verify_signed_token("dev01", "fw.bin", token) is True
        assert exp > int(time.time())

    def test_token_rejected_for_wrong_device(self):
        token, _ = make_signed_token("dev01", "fw.bin", ttl_sec=300)
        assert verify_signed_token("dev02", "fw.bin", token) is False

    def test_token_rejected_for_wrong_filename(self):
        token, _ = make_signed_token("dev01", "fw.bin", ttl_sec=300)
        assert verify_signed_token("dev01", "other.bin", token) is False

    def test_token_rejected_when_expired(self):
        token, _ = make_signed_token("dev01", "fw.bin", ttl_sec=-10)
        assert verify_signed_token("dev01", "fw.bin", token) is False

    def test_token_rejected_when_malformed(self):
        assert verify_signed_token("dev01", "fw.bin", "") is False
        assert verify_signed_token("dev01", "fw.bin", "no-dot") is False
        assert verify_signed_token("dev01", "fw.bin", "abc.xyz") is False


# ─── sha256_file ────────────────────────────────────────────────────────────

def test_sha256_file_matches_stdlib(tmp_path: Path):
    payload = b"firmware-binary-bytes" * 1024
    f = tmp_path / "blob.bin"
    f.write_bytes(payload)
    assert sha256_file(f) == hashlib.sha256(payload).hexdigest()


# ─── next_version + firmware_filename ───────────────────────────────────────

def test_next_version_format_matches_release_convention():
    fixed = datetime(2026, 5, 9, 15, 46, tzinfo=timezone.utc)
    assert next_version(now=fixed, build=1) == "v20260509.1546.1"
    assert next_version(now=fixed, build=7) == "v20260509.1546.7"


def test_firmware_filename_escapes_path_separators():
    assert firmware_filename("esp32_demo01", "v20260516.0344.1") == "esp32_demo01_v20260516.0344.1.bin"
    assert "/" not in firmware_filename("dev", "v1/2/3")
    assert "\\" not in firmware_filename("dev", "v1\\2\\3")


# ─── _compare_versions ─────────────────────────────────────────────────────

class TestCompareVersions:
    def test_equal(self):
        assert _compare_versions("v20260516.0344.1", "v20260516.0344.1") == 0

    def test_greater_by_build_number(self):
        assert _compare_versions("v20260516.0344.2", "v20260516.0344.1") == 1

    def test_less_by_date(self):
        assert _compare_versions("v20260509.1546.9", "v20260510.1556.1") == -1

    def test_handles_leading_v_strip(self):
        # Both should parse to same numeric tuple irrespective of leading 'v'.
        assert _compare_versions("v1.0.0", "1.0.0") == 0


# ─── OTAService __init__ behavior ──────────────────────────────────────────

class TestOTAServiceInit:
    def test_strips_trailing_slash_from_api_base_url(self):
        svc = OTAService(mqtt_server=object(), api_base_url="http://example:5000/")
        assert svc.api_base_url == "http://example:5000"

    def test_keeps_url_without_trailing_slash(self):
        svc = OTAService(mqtt_server=object(), api_base_url="http://example:5000")
        assert svc.api_base_url == "http://example:5000"

    def test_strips_multiple_trailing_slashes_to_one_pass(self):
        # `.rstrip('/')` removes all trailing slashes — verify behavior.
        svc = OTAService(mqtt_server=object(), api_base_url="http://example:5000///")
        assert svc.api_base_url == "http://example:5000"
