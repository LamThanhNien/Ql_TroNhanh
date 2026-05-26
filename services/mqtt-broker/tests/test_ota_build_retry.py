"""Tests for OTA build error handling: validation, log capture, retry logic."""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch, call

import pytest

# Force import from backend/ to avoid root config.py conflict
_backend = Path(__file__).resolve().parents[1] / "backend"

# Load config.config from backend
_config_spec = importlib.util.spec_from_file_location(
    "config.config", str(_backend / "config" / "config.py"),
    submodule_search_locations=[str(_backend / "config")]
)
_config_mod = importlib.util.module_from_spec(_config_spec)
sys.modules["config"] = _config_mod.parent if hasattr(_config_mod, 'parent') else type(sys)('config')
sys.modules["config"].__path__ = [str(_backend / "config")]
sys.modules["config.config"] = _config_mod
_config_spec.loader.exec_module(_config_mod)
Config = _config_mod.Config

# Load services.ota_service from backend
_ota_spec = importlib.util.spec_from_file_location(
    "services.ota_service", str(_backend / "services" / "ota_service.py")
)
_ota_mod = importlib.util.module_from_spec(_ota_spec)
if "services" not in sys.modules:
    sys.modules["services"] = type(sys)('services')
    sys.modules["services"].__path__ = [str(_backend / "services")]
sys.modules["services.ota_service"] = _ota_mod
_ota_spec.loader.exec_module(_ota_mod)
OTAService = _ota_mod.OTAService
OTARegistry = _ota_mod.OTARegistry
registry = _ota_mod.registry


# ── Fixtures ─────────────────────────────────────────────────────────────

@pytest.fixture
def tmp_project(tmp_path):
    """Create a fake ESP32 project directory with .ino file."""
    project = tmp_path / "Esp32demo"
    project.mkdir()
    (project / "Esp32demo.ino").write_text("void setup() {} void loop() {}")
    (project / "platformio.ini").write_text("[env:esp32dev]\nplatform = espressif32")
    return project


@pytest.fixture
def tmp_header(tmp_path):
    """Create a valid anomaly_rules.h file."""
    header = tmp_path / "anomaly_rules.h"
    header.write_text("#ifndef ANOMALY_RULES_H\n#define ANOMALY_RULES_H\n#endif\n")
    return header


@pytest.fixture
def empty_header(tmp_path):
    """Create an empty anomaly_rules.h file."""
    header = tmp_path / "anomaly_rules.h"
    header.write_text("")
    return header


@pytest.fixture
def ota_service():
    """Create OTAService instance with mock mqtt_server."""
    mock_mqtt = MagicMock()
    return OTAService(mqtt_server=mock_mqtt, api_base_url="http://localhost:5000")


@pytest.fixture
def deployment_id():
    return "dep_test_20260504_001"


# ── Tests for _validate_build_prerequisites ──────────────────────────────

class TestValidateBuildPrerequisites:
    """Test pre-build validation checks."""

    def test_raise_when_project_dir_missing(self, ota_service, tmp_header):
        """Should raise RuntimeError when project directory doesn't exist."""
        fake_path = Path("/nonexistent/project")
        with pytest.raises(RuntimeError, match="ESP32 project not found"):
            ota_service._validate_build_prerequisites(fake_path, tmp_header)

    def test_raise_when_no_ino_file(self, ota_service, tmp_header, tmp_path):
        """Should raise RuntimeError when no .ino file in project."""
        empty_project = tmp_path / "empty_project"
        empty_project.mkdir()
        with pytest.raises(RuntimeError, match="No .ino file found"):
            ota_service._validate_build_prerequisites(empty_project, tmp_header)

    def test_raise_when_header_missing(self, ota_service, tmp_project, tmp_path):
        """Should raise RuntimeError when anomaly_rules.h doesn't exist."""
        missing_header = tmp_path / "nonexistent.h"
        with pytest.raises(RuntimeError, match="anomaly_rules.h is missing"):
            ota_service._validate_build_prerequisites(tmp_project, missing_header)

    def test_raise_when_header_empty(self, ota_service, tmp_project, empty_header):
        """Should raise RuntimeError when anomaly_rules.h is empty."""
        with pytest.raises(RuntimeError, match="anomaly_rules.h is missing or empty"):
            ota_service._validate_build_prerequisites(tmp_project, empty_header)

    @patch("services.ota_service.shutil.which", return_value=None)
    def test_raise_when_pio_not_found(self, mock_which, ota_service, tmp_project, tmp_header):
        """Should raise RuntimeError when PlatformIO is not in PATH."""
        with pytest.raises(RuntimeError, match="PlatformIO CLI.*not found in PATH"):
            ota_service._validate_build_prerequisites(tmp_project, tmp_header)

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_raise_when_pio_version_fails(self, mock_which, mock_run, ota_service, tmp_project, tmp_header):
        """Should raise RuntimeError when pio --version returns non-zero."""
        mock_run.return_value = MagicMock(returncode=1, stderr="pio: command not found")
        with pytest.raises(RuntimeError, match="PlatformIO version check failed"):
            ota_service._validate_build_prerequisites(tmp_project, tmp_header)

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_pass_when_all_valid(self, mock_which, mock_run, ota_service, tmp_project, tmp_header):
        """Should not raise when all prerequisites are met."""
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        # Should not raise
        ota_service._validate_build_prerequisites(tmp_project, tmp_header)


# ── Tests for _run_build ─────────────────────────────────────────────────

class TestRunBuild:
    """Test build step with output capture and log saving."""

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_save_build_log_on_success(self, mock_which, mock_run, ota_service,
                                        tmp_project, tmp_header, deployment_id, tmp_path):
        """Should save build log even when build succeeds."""
        # Setup: create firmware.bin output
        pio_build = tmp_project / ".pio" / "build" / "esp32dev"
        pio_build.mkdir(parents=True)
        firmware = pio_build / "firmware.bin"
        firmware.write_bytes(b"\x00" * 100)

        # First call = pio --version (validation), second call = pio run (build)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # pio --version
            MagicMock(returncode=0, stdout="Compiling...\nLinking...\nDone.", stderr=""),  # pio run
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60):
            result = ota_service._run_build("esp32_test", deployment_id, tmp_header)

        assert result == firmware
        log_file = tmp_path / "build_logs" / f"{deployment_id}_build.log"
        assert log_file.exists()
        log_content = log_file.read_text()
        assert "BUILD LOG" in log_content
        assert "Exit code: 0" in log_content
        assert "Compiling..." in log_content

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_save_build_log_on_failure(self, mock_which, mock_run, ota_service,
                                        tmp_project, tmp_header, deployment_id, tmp_path):
        """Should save build log when build fails."""
        # First call = pio --version (validation), second call = pio run (build)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # pio --version
            MagicMock(
                returncode=1,
                stdout="Compiling...\n",
                stderr="src/main.cpp:45:10: error: 'WiFiManager' was not declared\n*** Error 1\n",
            ),  # pio run
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60):
            with pytest.raises(RuntimeError, match="PlatformIO build failed.*exit code 1"):
                ota_service._run_build("esp32_test", deployment_id, tmp_header)

        log_file = tmp_path / "build_logs" / f"{deployment_id}_build.log"
        assert log_file.exists()
        log_content = log_file.read_text()
        assert "Exit code: 1" in log_content
        assert "WiFiManager" in log_content

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_error_message_includes_tail_lines(self, mock_which, mock_run, ota_service,
                                                tmp_project, tmp_header, deployment_id, tmp_path):
        """Should include last 10 lines of stderr in error message."""
        # Generate 20 lines of error output
        error_lines = [f"error line {i}" for i in range(20)]
        # First call = pio --version (validation), second call = pio run (build)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # pio --version
            MagicMock(returncode=1, stdout="", stderr="\n".join(error_lines)),  # pio run
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60):
            with pytest.raises(RuntimeError, match="error line 19") as exc_info:
                ota_service._run_build("esp32_test", deployment_id, tmp_header)

        # Should contain last line and log path
        error_msg = str(exc_info.value)
        assert "error line 19" in error_msg
        assert "Full log:" in error_msg

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_raise_on_timeout(self, mock_which, mock_run, ota_service,
                               tmp_project, tmp_header, deployment_id, tmp_path):
        """Should raise RuntimeError with timeout message."""
        # First call = pio --version (validation), second call = pio run (timeout)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # pio --version
            subprocess.TimeoutExpired(cmd="pio run", timeout=60),  # pio run timeout
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60):
            with pytest.raises(RuntimeError, match="build timeout"):
                ota_service._run_build("esp32_test", deployment_id, tmp_header)

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_raise_when_firmware_bin_missing(self, mock_which, mock_run, ota_service,
                                              tmp_project, tmp_header, deployment_id, tmp_path):
        """Should raise when firmware.bin not found after successful build."""
        # First call = pio --version (validation), second call = pio run (success but no bin)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # pio --version
            MagicMock(returncode=0, stdout="Done.", stderr=""),  # pio run
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60):
            with pytest.raises(RuntimeError, match="firmware.bin not found"):
                ota_service._run_build("esp32_test", deployment_id, tmp_header)

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_backup_existing_header(self, mock_which, mock_run, ota_service,
                                     tmp_project, tmp_header, deployment_id, tmp_path):
        """Should backup existing anomaly_rules.h before copying new one."""
        # Put existing header in project
        existing_header = tmp_project / "anomaly_rules.h"
        existing_header.write_text("#define OLD_HEADER 1")

        # Create firmware.bin
        pio_build = tmp_project / ".pio" / "build" / "esp32dev"
        pio_build.mkdir(parents=True)
        (pio_build / "firmware.bin").write_bytes(b"\x00")

        # First call = pio --version (validation), second call = pio run (success)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # pio --version
            MagicMock(returncode=0, stdout="", stderr=""),  # pio run
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60):
            ota_service._run_build("esp32_test", deployment_id, tmp_header)

        backup = tmp_project / "anomaly_rules.h.bak"
        assert backup.exists()
        assert "OLD_HEADER" in backup.read_text()


# ── Tests for _run_build_with_retry ──────────────────────────────────────

class TestRunWithRetry:
    """Test retry logic for build step."""

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_no_retry_on_success(self, mock_which, mock_run, ota_service,
                                  tmp_project, tmp_header, deployment_id, tmp_path):
        """Should not retry when build succeeds on first attempt."""
        pio_build = tmp_project / ".pio" / "build" / "esp32dev"
        pio_build.mkdir(parents=True)
        (pio_build / "firmware.bin").write_bytes(b"\x00")

        # pio --version (validation) + pio run (success)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # validation
            MagicMock(returncode=0, stdout="OK", stderr=""),  # build
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60), \
             patch("services.ota_service.time.sleep") as mock_sleep:
            result = ota_service._run_build_with_retry(
                "esp32_test", deployment_id, tmp_header, max_retries=2
            )

        assert result.exists()
        mock_sleep.assert_not_called()  # No retry = no sleep

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_retry_on_transient_failure(self, mock_which, mock_run, ota_service,
                                         tmp_project, tmp_header, deployment_id, tmp_path):
        """Should retry on transient build failure (e.g., network error)."""
        pio_build = tmp_project / ".pio" / "build" / "esp32dev"
        pio_build.mkdir(parents=True)
        (pio_build / "firmware.bin").write_bytes(b"\x00")

        # Calls: pio --version (validation 1), pio run (fail), pio --version (validation 2), pio run (success)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # pio --version attempt 1
            MagicMock(returncode=1, stdout="", stderr="Error: Could not connect to platformio.org"),  # pio run attempt 1
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # pio --version attempt 2
            MagicMock(returncode=0, stdout="Done.", stderr=""),  # pio run attempt 2
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60), \
             patch("services.ota_service.time.sleep") as mock_sleep:
            result = ota_service._run_build_with_retry(
                "esp32_test", deployment_id, tmp_header, max_retries=2
            )

        assert result.exists()
        mock_sleep.assert_called_once()  # Slept once before retry

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_no_retry_on_non_transient_error(self, mock_which, mock_run, ota_service,
                                              tmp_project, tmp_header, deployment_id, tmp_path):
        """Should NOT retry on non-transient errors (missing .ino, project not found)."""
        # Create project without .ino file
        empty_project = tmp_path / "empty_project"
        empty_project.mkdir()

        with patch.object(Config, "ESP32_PROJECT_DIR", empty_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch("services.ota_service.time.sleep") as mock_sleep:
            with pytest.raises(RuntimeError, match="No .ino file found"):
                ota_service._run_build_with_retry(
                    "esp32_test", deployment_id, tmp_header, max_retries=2
                )

        mock_sleep.assert_not_called()  # Non-transient = no retry

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_raise_after_max_retries(self, mock_which, mock_run, ota_service,
                                      tmp_project, tmp_header, deployment_id, tmp_path):
        """Should raise after exhausting all retry attempts."""
        # All attempts fail: pio --version (ok) + pio run (fail) for each attempt
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # validation attempt 1
            MagicMock(returncode=1, stdout="", stderr="Error: network timeout"),  # build attempt 1
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # validation attempt 2
            MagicMock(returncode=1, stdout="", stderr="Error: network timeout"),  # build attempt 2
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # validation attempt 3
            MagicMock(returncode=1, stdout="", stderr="Error: network timeout"),  # build attempt 3
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60), \
             patch("services.ota_service.time.sleep"):
            with pytest.raises(RuntimeError, match="Build failed after 3 attempts"):
                ota_service._run_build_with_retry(
                    "esp32_test", deployment_id, tmp_header, max_retries=2
                )

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_retry_count_matches_max_retries(self, mock_which, mock_run, ota_service,
                                               tmp_project, tmp_header, deployment_id, tmp_path):
        """Should attempt exactly max_retries + 1 times."""
        # Each attempt: pio --version (ok) + pio run (fail)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # validation attempt 1
            MagicMock(returncode=1, stdout="", stderr="Error: transient"),  # build attempt 1
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # validation attempt 2
            MagicMock(returncode=1, stdout="", stderr="Error: transient"),  # build attempt 2
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # validation attempt 3
            MagicMock(returncode=1, stdout="", stderr="Error: transient"),  # build attempt 3
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60), \
             patch("services.ota_service.time.sleep"):
            with pytest.raises(RuntimeError, match="Build failed after"):
                ota_service._run_build_with_retry(
                    "esp32_test", deployment_id, tmp_header, max_retries=2
                )

        # Should be called 6 times: 3 attempts x (1 validation + 1 build)
        assert mock_run.call_count == 6

    @patch("services.ota_service.subprocess.run")
    @patch("services.ota_service.shutil.which", return_value="/usr/bin/pio")
    def test_no_retry_when_max_retries_zero(self, mock_which, mock_run, ota_service,
                                             tmp_project, tmp_header, deployment_id, tmp_path):
        """Should not retry when max_retries=0."""
        # One attempt: pio --version (ok) + pio run (fail)
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout="6.x.x", stderr=""),  # validation
            MagicMock(returncode=1, stdout="", stderr="Error: build failed"),  # build
        ]

        with patch.object(Config, "ESP32_PROJECT_DIR", tmp_project), \
             patch.object(Config, "BUILD_LOG_DIR", tmp_path / "build_logs"), \
             patch.object(Config, "OTA_BUILD_TIMEOUT_SEC", 60), \
             patch("services.ota_service.time.sleep") as mock_sleep:
            with pytest.raises(RuntimeError, match="PlatformIO build failed"):
                ota_service._run_build_with_retry(
                    "esp32_test", deployment_id, tmp_header, max_retries=0
                )

        # Only 2 calls: 1 validation + 1 build
        assert mock_run.call_count == 2
        mock_sleep.assert_not_called()


# ── Tests for BUILD_LOG_DIR config ───────────────────────────────────────

class TestBuildLogDirConfig:
    """Test BUILD_LOG_DIR configuration."""

    def test_build_log_dir_default_value(self):
        """Default BUILD_LOG_DIR should be under FIRMWARE_DIR/build_logs."""
        assert "build_logs" in str(Config.BUILD_LOG_DIR)

    def test_build_log_dir_is_path_object(self):
        """BUILD_LOG_DIR should be a Path object."""
        assert isinstance(Config.BUILD_LOG_DIR, Path)
