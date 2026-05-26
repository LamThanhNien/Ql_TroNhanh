import time
from datetime import datetime, timezone
from config.config import Config
from config.device_config import config_manager

try:
    from database.db import get_session
    from repository.sensor_repository import (
        get_all_data as _repo_get_all,
        get_data_by_device as _repo_get_by_device,
        get_cumulative_summary as _repo_get_cumulative_summary,
        get_cumulative_by_device as _repo_get_cumulative_by_device,
        get_aggregation as _repo_get_aggregation,
        get_period_delta_sum as _repo_get_period_delta_sum,
        get_history as _repo_get_history,
        save_readings_batch as _repo_save_batch,
    )
    _DB_ENABLED = True
except ImportError:
    _DB_ENABLED = False


class DataService:
    """Service Layer: Business logic bridging the API and MQTT/DB layers."""

    def __init__(self, mqtt_server):
        self.mqtt = mqtt_server
        self.start_time = time.time()

    def get_overview(self):
        data = self.mqtt.get_all_data()
        if "system" in data:
            data["system"]["server_ip"] = Config.get_local_ip()
            data["system"]["mqtt_port"] = Config.MQTT_PORT
            data["system"]["web_port"] = Config.WEB_PORT
        
        # Inject cumulative totals from DB into the overview since RAM doesn't store them anymore
        if "sensors" in data:
            db_cumulatives = {c["device_id"]: c for c in self.get_cumulative_summary()}
            for did, sensorinfo in data["sensors"].items():
                db_cum = db_cumulatives.get(did, {})
                sensorinfo["cumulative_electricity"] = db_cum.get("cumulative_electricity", 0.0)
                sensorinfo["cumulative_water"] = db_cum.get("cumulative_water", 0.0)
                # Keep API backward compatibility
                sensorinfo["electricity"] = sensorinfo["cumulative_electricity"]
                sensorinfo["water"] = sensorinfo["cumulative_water"]

        return data

    def get_active_devices(self):
        data = self.mqtt.get_all_data()
        return [
            {
                "device_id": did,
                "status": d.get("status", "Unknown"),
                "is_online": d.get("is_online", False),
                "last_update": d.get("last_update", ""),
            }
            for did, d in data.get("sensors", {}).items()
        ]

    def get_device_detail(self, device_id):
        detail = self.mqtt.get_device_data(device_id)
        if detail and "sensor" in detail:
            # Inject cumulative totals from DB
            db_cum = self.get_cumulative_by_device(device_id) or {}
            detail["sensor"]["cumulative_electricity"] = db_cum.get("cumulative_electricity", 0.0)
            detail["sensor"]["cumulative_water"] = db_cum.get("cumulative_water", 0.0)
            detail["sensor"]["electricity"] = detail["sensor"]["cumulative_electricity"]
            detail["sensor"]["water"] = detail["sensor"]["cumulative_water"]
        return detail

    def _parse_dt(self, value):
        if not value:
            return None
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc)
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
        except ValueError:
            return None

    def get_history(self, device_id=None, limit=100, start_time=None, end_time=None):
        if _DB_ENABLED:
            s = get_session()
            try:
                return _repo_get_history(
                    s,
                    device_id=device_id,
                    limit=limit,
                    start_time=self._parse_dt(start_time),
                    end_time=self._parse_dt(end_time),
                )
            finally:
                s.close()
        return self.mqtt.get_history(device_id, limit)

    def get_all_settings(self):
        return config_manager.get_all_configs()

    def update_device_settings(self, body):
        device_id = body.pop("device_id", "__global__")
        new_cfg = config_manager.set_device_config(device_id, body)
        if device_id != "__global__":
            self.mqtt.set_device_thresholds(device_id, **body)
        return {"status": "success", "message": f"Updated config for {device_id}", "config": new_cfg}

    def get_db_history(self, limit=None):
        if not _DB_ENABLED:
            return []
        s = get_session()
        try:
            return _repo_get_all(s, limit)
        finally:
            s.close()

    def get_db_history_by_device(self, device_id, limit=None):
        if not _DB_ENABLED:
            return []
        s = get_session()
        try:
            return _repo_get_by_device(s, device_id, limit)
        finally:
            s.close()

    def get_cumulative_summary(self):
        db_rows = {}
        if _DB_ENABLED:
            s = get_session()
            try:
                for row in _repo_get_cumulative_summary(s):
                    db_rows[row["device_id"]] = row
            finally:
                s.close()

        result = []
        ram_data = self.mqtt.get_all_data().get("sensors", {})
        all_device_ids = set(db_rows.keys()) | set(ram_data.keys())

        for did in sorted(all_device_ids):
            ram = ram_data.get(did, {})
            db = db_rows.get(did, {})
            result.append({
                "device_id": did,
                "cumulative_electricity": db.get("cumulative_electricity", 0.0),
                "cumulative_water": db.get("cumulative_water", 0.0),
                "last_electricity": ram.get("last_electricity_delta", db.get("last_electricity", 0.0)),
                "last_water": ram.get("last_water_delta", db.get("last_water", 0.0)),
                "is_online": ram.get("is_online", False),
                "last_update": ram.get("last_update", db.get("updated_at", "")),
            })
        return result

    def get_cumulative_by_device(self, device_id):
        ram_data = self.mqtt.get_all_data().get("sensors", {}).get(device_id, {})
        db = {}
        if _DB_ENABLED:
            s = get_session()
            try:
                db = _repo_get_cumulative_by_device(s, device_id) or {}
            finally:
                s.close()
        
        if not db and not ram_data:
            return None
            
        return {
            "device_id": device_id,
            "cumulative_electricity": db.get("cumulative_electricity", 0.0),
            "cumulative_water": db.get("cumulative_water", 0.0),
            "last_electricity": ram_data.get("last_electricity_delta", db.get("last_electricity", 0.0)),
            "last_water": ram_data.get("last_water_delta", db.get("last_water", 0.0)),
            "is_online": ram_data.get("is_online", False),
            "last_update": ram_data.get("last_update", db.get("updated_at", "")),
        }

    def get_period_delta(self, device_id, start, end):
        if not _DB_ENABLED:
            return {"device_id": device_id, "electricity_delta_sum": 0.0, "water_delta_sum": 0.0}
        s = get_session()
        try:
            return _repo_get_period_delta_sum(s, device_id, start, end)
        finally:
            s.close()

    def get_aggregation(self, device_id=None, period="hourly"):
        if not _DB_ENABLED:
            return []
        s = get_session()
        try:
            return _repo_get_aggregation(s, device_id=device_id, period=period)
        finally:
            s.close()

    def get_ml_records(self, device_id=None, limit=None):
        records = (
            self.get_db_history_by_device(device_id, limit)
            if device_id else self.get_db_history(limit)
        )

        if not records:
            lim = limit or 1000
            raw = self.mqtt.get_history(device_id, lim)
            if device_id and "history" in raw:
                records = [
                    {
                        "timestamp": r.get("timestamp", r.get("time", "")),
                        "device_id": device_id,
                        "electricity_delta": r.get("electricity_delta", 0),
                        "water_delta": r.get("water_delta", 0),
                    }
                    for r in raw["history"]
                ]
            else:
                records = []
                for did, hist in raw.items():
                    if isinstance(hist, list):
                        for r in hist:
                            records.append({
                                "timestamp": r.get("timestamp", r.get("time", "")),
                                "device_id": did,
                                "electricity_delta": r.get("electricity_delta", 0),
                                "water_delta": r.get("water_delta", 0),
                            })
        return records

    def ingest_batch(self, records, client_ip="0.0.0.0"):
        if not records:
            return {"saved": 0, "duplicates": 0, "failed": 0}

        # Update in-memory runtime for realtime dashboard
        try:
            self.mqtt.ingest_readings(records, client_ip=client_ip)
        except Exception:
            pass

        if not _DB_ENABLED:
            return {"saved": 0, "duplicates": 0, "failed": 0}

        s = get_session()
        try:
            return _repo_save_batch(s, records)
        finally:
            s.close()
