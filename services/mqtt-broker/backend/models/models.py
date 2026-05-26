from collections import deque
from datetime import datetime
from config.device_config import config_manager


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _time_str() -> str:
    return datetime.now().strftime("%H:%M:%S")


class SensorData:
    """Stores latest sensor values and in-memory history per device."""

    MAX_HISTORY = 200
    MAX_ALERTS = 50

    def __init__(self, device_id: str):
        self.device_id = device_id

        # Only deltas are stored in RAM; DB handles cumulative totals.
        self.last_electricity_delta = 0.0
        self.last_water_delta = 0.0

        self.status = "Chua ket noi"
        self.last_update_time = _now()
        self.message_count = 0
        self.last_anomaly = {
            "active": False,
            "class": "NONE",
            "score": 0,
            "confidence": 0,
            "triggered": False,
            "cooldown_until": "",
        }
        self._last_alert_epoch = 0.0

        # Use deque for O(1) append/evict instead of O(n) list.pop(0)
        self.data_history: deque = deque(maxlen=self.MAX_HISTORY)
        self.alerts: deque = deque(maxlen=self.MAX_ALERTS)

        cfg = config_manager.get_device_config(device_id)
        self.alert_elec_high = cfg.get("alert_elec_high", 500.0)
        self.alert_elec_low = cfg.get("alert_elec_low", 0.0)
        self.alert_water_high = cfg.get("alert_water_high", 200.0)
        self.alert_water_low = cfg.get("alert_water_low", 0.0)
        self.alert_cooldown_sec = int(cfg.get("alert_cooldown_sec", 120))

    def update_reading(self, electricity_delta: float, water_delta: float, anomaly: dict = None) -> None:
        self.last_electricity_delta = float(electricity_delta)
        self.last_water_delta = float(water_delta)
        self._record(anomaly=anomaly)

    def update_status(self, status: str) -> None:
        self.status = status
        self.last_update_time = _now()

    def _record(self, anomaly: dict = None) -> None:
        self.last_update_time = _now()
        self.message_count += 1
        item = {
            "time": _time_str(),
            "timestamp": self.last_update_time,
            "electricity_delta": self.last_electricity_delta,
            "water_delta": self.last_water_delta,
        }
        if anomaly:
            normalized = self._normalize_anomaly(anomaly)
            self.last_anomaly = normalized
            item["anomaly"] = normalized
            self._maybe_raise_alert(normalized)
        self.data_history.append(item)

    def _alert(self, alert_type: str, message: str) -> None:
        self.alerts.appendleft({
            "type": alert_type,
            "message": message,
            "time": _now(),
            "device_id": self.device_id,
        })
        print(f"[ALERT] {self.device_id}: {message}")

    def _normalize_anomaly(self, anomaly: dict) -> dict:
        if not isinstance(anomaly, dict):
            return self.last_anomaly
        active = bool(anomaly.get("active", False))
        cls = str(anomaly.get("class", "NONE") or "NONE").upper()
        score = int(anomaly.get("score", 0) or 0)
        confidence = int(anomaly.get("confidence", 0) or 0)
        triggered = bool(anomaly.get("triggered", False))
        return {
            "active": active,
            "class": cls,
            "score": max(0, min(score, 255)),
            "confidence": max(0, min(confidence, 100)),
            "triggered": triggered,
            "cooldown_until": self.last_anomaly.get("cooldown_until", ""),
        }

    def _maybe_raise_alert(self, anomaly: dict) -> None:
        now = datetime.now().timestamp()
        active = bool(anomaly.get("active", False))
        cls = anomaly.get("class", "NONE")
        if not active or cls == "NONE":
            self.last_anomaly["cooldown_until"] = ""
            return

        cooldown = max(1, int(self.alert_cooldown_sec))
        in_cooldown = (now - self._last_alert_epoch) < cooldown
        if in_cooldown:
            until = datetime.fromtimestamp(self._last_alert_epoch + cooldown).strftime("%Y-%m-%d %H:%M:%S")
            self.last_anomaly["cooldown_until"] = until
            return

        self._last_alert_epoch = now
        until = datetime.fromtimestamp(now + cooldown).strftime("%Y-%m-%d %H:%M:%S")
        self.last_anomaly["cooldown_until"] = until
        msg = f"{cls} detected (score={anomaly.get('score', 0)}, confidence={anomaly.get('confidence', 0)}%)"
        self._alert(cls, msg)

    def is_online(self, timeout: int = 300) -> bool:
        try:
            elapsed = (
                datetime.now() - datetime.strptime(self.last_update_time, "%Y-%m-%d %H:%M:%S")
            ).total_seconds()
            return elapsed < timeout
        except Exception:
            return False

    def get_thresholds(self) -> dict:
        return {
            "alert_elec_high": self.alert_elec_high,
            "alert_elec_low": self.alert_elec_low,
            "alert_water_high": self.alert_water_high,
            "alert_water_low": self.alert_water_low,
            "alert_cooldown_sec": self.alert_cooldown_sec,
        }

    def set_thresholds(self, **kwargs) -> None:
        alias_map = {
            "elec_high": "alert_elec_high",
            "elec_low": "alert_elec_low",
            "water_high": "alert_water_high",
            "water_low": "alert_water_low",
        }
        for key, full_key in {**{k: k for k in self.get_thresholds()}, **alias_map}.items():
            val = kwargs.get(key)
            if val is not None:
                if full_key == "alert_cooldown_sec":
                    setattr(self, full_key, int(val))
                else:
                    setattr(self, full_key, float(val))
        config_manager.set_device_config(self.device_id, self.get_thresholds())

    def to_dict(self, timeout: int = 300) -> dict:
        now_str = _now()
        alerts_list = list(self.alerts)
        return {
            "device_id": self.device_id,
            "last_electricity_delta": self.last_electricity_delta,
            "last_water_delta": self.last_water_delta,
            "anomaly": self.last_anomaly,
            "timestamp": self.last_update_time,
            "status": self.status,
            "last_update": self.last_update_time,
            "last_update_time": self.last_update_time,
            "message_count": self.message_count,
            "is_online": self.is_online(timeout),
            "alerts": alerts_list[:10],
            "alert_thresholds": self.get_thresholds(),
            "has_alert": any(now_str[:16] == a["time"][:16] for a in alerts_list[:5]),
        }


class DeviceConnection:
    """Tracks connection metadata for a single device."""

    def __init__(self, device_id: str, ip_address: str):
        self.device_id = device_id
        self.ip_address = ip_address
        self.connect_time = datetime.now()
        # Store as datetime to avoid the midnight date-stitching bug
        self.last_seen_dt = datetime.now()
        self.message_count = 0
        self.is_active = True

    def touch(self) -> None:
        self.last_seen_dt = datetime.now()
        self.message_count += 1

    @property
    def last_seen(self) -> str:
        """String representation for display compatibility."""
        return self.last_seen_dt.strftime("%H:%M:%S")

    def to_dict(self) -> dict:
        return {
            "device_id": self.device_id,
            "ip_address": self.ip_address,
            "connect_time": self.connect_time.strftime("%H:%M:%S"),
            "last_seen": self.last_seen,
            "message_count": self.message_count,
            "is_active": self.is_active,
        }
