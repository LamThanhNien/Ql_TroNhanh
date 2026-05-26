import os
import socket
import warnings
from pathlib import Path


class Config:
    MDNS_NAME = "esp32-sensor-server"
    HOST = "0.0.0.0"
    MQTT_PORT = 1883
    WEB_PORT = 5000

    BACKEND_ROOT = Path(__file__).resolve().parent.parent
    REPO_ROOT = BACKEND_ROOT.parent.parent.parent

    FIRMWARE_DIR = Path(os.environ.get("OTA_FIRMWARE_DIR", str(BACKEND_ROOT / "uploads" / "firmware")))
    FIRMWARE_REGISTRY = FIRMWARE_DIR / "registry.json"
    DEPLOYMENT_REGISTRY = FIRMWARE_DIR / "deployments.json"

    SVM_DIR = Path(os.environ.get("SVM_DIR", str(REPO_ROOT / "services" / "SVM")))
    ESP32_PROJECT_DIR = Path(os.environ.get("ESP32_PROJECT_DIR",
                                            str(REPO_ROOT / "services" / "mqtt-broker" / "Code_esp32" / "Esp32demo")))
    BUILD_LOG_DIR = Path(os.environ.get("BUILD_LOG_DIR", str(FIRMWARE_DIR / "build_logs")))

    REQUIRE_MQTT_AUTH = os.environ.get("REQUIRE_MQTT_AUTH", "false").lower() == "true"

    PIO_PATH = os.environ.get("PIO_PATH", "")

    _ota_secret = os.environ.get("OTA_TOKEN_SECRET", "")
    if not _ota_secret:
        warnings.warn(
            "OTA_TOKEN_SECRET env var not set — using insecure default. "
            "Set it in .env or docker-compose.yml before deploying.",
            RuntimeWarning, stacklevel=2,
        )
        _ota_secret = "change-me-ota-secret"
    OTA_TOKEN_SECRET = _ota_secret
    OTA_TOKEN_TTL_SEC = int(os.environ.get("OTA_TOKEN_TTL_SEC", "1800"))

    OTA_TRAIN_TIMEOUT_SEC = int(os.environ.get("OTA_TRAIN_TIMEOUT_SEC", "900"))
    OTA_BUILD_TIMEOUT_SEC = int(os.environ.get("OTA_BUILD_TIMEOUT_SEC", "900"))
    OTA_STATUS_WAIT_SEC = int(os.environ.get("OTA_STATUS_WAIT_SEC", "600"))
    OTA_MAX_RETRIES = int(os.environ.get("OTA_MAX_RETRIES", "2"))

    # Minimum seconds between retrains per device (0 = no cooldown)
    RETRAIN_COOLDOWN_SEC = int(os.environ.get("RETRAIN_COOLDOWN_SEC", "0"))

    TOPIC_FORMATS = {
        "electricity": "{device_id}/sensor/electricity",
        "water": "{device_id}/sensor/water",
        "status": "{device_id}/sensor/status",
        "data": "{device_id}/sensor/data",
        "ack": "{device_id}/ack",
    }

    MAX_DEVICES = 20
    DEVICE_TIMEOUT = 60

    @staticmethod
    def get_local_ip():
        """Return the machine's true physical LAN IP address."""
        # Method 1: Connect to Google DNS to force OS routing via physical gateway
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 1))
                ip = s.getsockname()[0]
            # If IP looks like Docker/Hyper-V/WSL internal subnets, fall back
            if ip.startswith("172.") or ip.startswith("127.") or ip.startswith("169.254."):
                raise ValueError("Found virtual/internal IP")
            return ip
        except Exception:
            pass
            
        # Method 2: Manual search filtering known virtual network ranges
        try:
            for candidate in socket.gethostbyname_ex(socket.gethostname())[2]:
                if candidate.startswith("127.") or candidate.startswith("169.254."): continue
                if candidate.startswith("172."): continue  # Often Docker/WSL
                if candidate.startswith("192.168.56.") or candidate.startswith("192.168.99."): continue # VirtualBox
                return candidate
        except Exception:
            pass
            
        return "127.0.0.1"

    @staticmethod
    def get_network_info():
        """Basic network info dict used by discovery and dashboard."""
        ip = Config.get_local_ip()
        info = {
            "local_ip": ip,
            "hostname": socket.gethostname(),
            "mqtt_port": Config.MQTT_PORT,
            "web_port": Config.WEB_PORT,
            "mdns_name": Config.MDNS_NAME,
        }
        if ip.count('.') == 3 and not ip.startswith("127."):
            prefix = '.'.join(ip.split('.')[:3])
            info["network_prefix"] = prefix
            info["broadcast_ip"] = f"{prefix}.255"
        return info
