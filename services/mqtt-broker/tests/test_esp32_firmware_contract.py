import re
from pathlib import Path


SERVICE_ROOT = Path(__file__).resolve().parents[1]
ESP32_ROOT = SERVICE_ROOT / "Code_esp32" / "Esp32demo"


def _read(name: str) -> str:
    return (ESP32_ROOT / name).read_text(encoding="utf-8")


def _has_define(config: str, name: str, value: str | None = None) -> bool:
    """Whitespace-tolerant `#define NAME VALUE` matcher."""
    pattern = rf'#define\s+{re.escape(name)}\b'
    if value is not None:
        pattern += rf'\s+{re.escape(value)}'
    return re.search(pattern, config) is not None


def test_dev_config_keeps_local_auth_optional():
    config = _read("config.dev.h")

    assert _has_define(config, "MQTT_HOST")
    assert _has_define(config, "MQTT_PORT", "1883")
    assert 'MQTT_USER' not in config
    assert 'MQTT_PASS' not in config


def test_prod_config_requires_device_credentials():
    config = _read("config.prod.h")

    assert _has_define(config, "MQTT_HOST", '"mqtt.qltro.online"')
    assert _has_define(config, "MQTT_PORT", "1883")
    assert _has_define(config, "MQTT_USER")
    assert _has_define(config, "MQTT_PASS")
    assert _has_define(config, "DEVICE_ID")


def test_firmware_uses_device_topic_and_totals_in_payload():
    source = _read("Esp32demo.ino")

    assert 'char topicBuf[96];' in source
    assert '"%s/sensor/data", DEVICE_ID' in source
    assert '\\"electricity_total\\":%.6f' in source
    assert '\\"water_total\\":%.2f' in source
    assert 'mqttClient.publish(topicBuf, jsonBuf);' in source


def test_firmware_sends_structured_anomaly_object():
    source = _read("Esp32demo.ino")

    assert '\\"anomaly\\":{\\"active\\":%s,\\"class\\":\\"%s\\",\\"score\\":%d,\\"confidence\\":%d,\\"triggered\\":%s}' in source


def test_firmware_has_dev_discovery_and_prod_fixed_host_paths():
    source = _read("Esp32demo.ino")

    assert "discoverBroker()" in source
    assert "resolveMqttHost()" in source
    assert "#if USE_PROD" in source
    assert 'return String(MQTT_HOST);' in source
    assert 'return discoverBroker();' in source


def test_firmware_connects_without_auth_in_dev_and_with_auth_in_prod():
    source = _read("Esp32demo.ino")

    assert "mqttClient.connect(DEVICE_ID, MQTT_USERNAME, MQTT_PASSWORD)" in source
    assert "mqttClient.connect(DEVICE_ID)" in source
