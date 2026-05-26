import json
import os
import threading


# Always resolve relative to this file's directory, not the process CWD.
_HERE = os.path.dirname(os.path.abspath(__file__))           # …/backend/config
_BACKEND = os.path.dirname(_HERE)                             # …/backend
_DEFAULT_CONFIG_PATH = os.path.join(_BACKEND, "device_config.json")


class DeviceConfigManager:
    """Persistent JSON-backed config store for device alert thresholds and global settings."""

    def __init__(self, filename: str = _DEFAULT_CONFIG_PATH):
        self.filename = filename
        self._lock = threading.Lock()
        self.configs = self._load()

    def _load(self) -> dict:
        if not os.path.exists(self.filename):
            return {}
        try:
            with open(self.filename, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save(self) -> None:
        try:
            with open(self.filename, "w", encoding="utf-8") as f:
                json.dump(self.configs, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Config] Save failed: {e}")

    def get_device_config(self, device_id: str) -> dict:
        with self._lock:
            return dict(self.configs.get(device_id, {}))

    def set_device_config(self, device_id: str, values: dict) -> dict:
        with self._lock:
            self.configs.setdefault(device_id, {}).update(values)
            self._save()
            return dict(self.configs[device_id])

    def get_all_configs(self) -> dict:
        with self._lock:
            return dict(self.configs)


config_manager = DeviceConfigManager()
