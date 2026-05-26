from flask import jsonify, request, Response, send_from_directory, abort
from config.config import Config
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import gzip
import hashlib
import csv
import io
import json as _json
import os

from services.ota_service import OTAService, registry as ota_registry, verify_signed_token


def parse_iso_ts(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_decimal(value, field_name):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"Invalid number for {field_name}")


def normalize_ingest_payload(payload):
    if payload is None:
        raise ValueError("Missing JSON body")

    if isinstance(payload, dict) and "batch" in payload:
        payload = payload.get("batch")

    if isinstance(payload, dict):
        payload = [payload]

    if not isinstance(payload, list):
        raise ValueError("Payload must be a list or a batch object")

    normalized = []
    for idx, item in enumerate(payload):
        if isinstance(item, (list, tuple)):
            if len(item) < 6:
                raise ValueError(f"Record {idx} must have 6 values")
            device_id, ts_ms, e, e_total, w, w_total = item[:6]
            record = {
                "device_id": device_id,
                "ts_ms": ts_ms,
                "e": e,
                "e_total": e_total,
                "w": w,
                "w_total": w_total,
            }
        elif isinstance(item, dict):
            record = item
        else:
            raise ValueError(f"Record {idx} must be object or array")

        device_id = record.get("device_id")
        if not device_id or not isinstance(device_id, str):
            raise ValueError(f"Record {idx} missing device_id")

        ts_ms = record.get("ts_ms")
        ts_iso = record.get("ts")
        if ts_ms is not None:
            try:
                ts_ms_int = int(ts_ms)
            except (TypeError, ValueError):
                raise ValueError(f"Record {idx} invalid ts_ms")
            dt_utc = datetime.fromtimestamp(ts_ms_int / 1000.0, tz=timezone.utc)
        else:
            dt_utc = parse_iso_ts(ts_iso)
            if dt_utc is None:
                raise ValueError(f"Record {idx} requires ts_ms or ts")
            ts_ms_int = int(dt_utc.timestamp() * 1000)

        e = to_decimal(record.get("e"), "e")
        e_total = to_decimal(record.get("e_total"), "e_total")
        w = to_decimal(record.get("w"), "w")
        w_total = to_decimal(record.get("w_total"), "w_total")

        iso_ts = dt_utc.isoformat().replace("+00:00", "Z")
        msg_hash = hashlib.sha1(f"{e}|{e_total}|{w}|{w_total}".encode("utf-8")).hexdigest()[:10]
        message_id = f"{device_id}:{ts_ms_int}:{msg_hash}"

        normalized.append({
            "device_id": device_id,
            "ts": dt_utc,
            "ts_iso": iso_ts,
            "ts_ms": ts_ms_int,
            "e": e,
            "e_total": e_total,
            "w": w,
            "w_total": w_total,
            "message_id": message_id,
        })

    seen = set()
    deduped = []
    for rec in normalized:
        if rec["message_id"] in seen:
            continue
        seen.add(rec["message_id"])
        deduped.append(rec)
    return deduped


def format_ts(value):
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        return value.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
    if isinstance(value, str):
        dt = parse_iso_ts(value)
        if dt is not None:
            return dt.isoformat().replace("+00:00", "Z")
        try:
            dt2 = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
            return dt2.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
        except ValueError:
            return value.replace(" ", "T")
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def register_routes(app, data_service):
    """API Layer: Controller — receives HTTP requests and returns JSON."""


    def _parse_iso_ts(value):
        if not value:
            return None
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    def _to_decimal(value, field_name):
        try:
            return Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError(f"Invalid number for {field_name}")

    def _normalize_ingest_payload(payload):
        if payload is None:
            raise ValueError("Missing JSON body")

        if isinstance(payload, dict) and "batch" in payload:
            payload = payload.get("batch")

        if isinstance(payload, dict):
            payload = [payload]

        if not isinstance(payload, list):
            raise ValueError("Payload must be a list or a batch object")

        normalized = []
        for idx, item in enumerate(payload):
            if isinstance(item, (list, tuple)):
                if len(item) < 6:
                    raise ValueError(f"Record {idx} must have 6 values")
                device_id, ts_ms, e, e_total, w, w_total = item[:6]
                record = {
                    "device_id": device_id,
                    "ts_ms": ts_ms,
                    "e": e,
                    "e_total": e_total,
                    "w": w,
                    "w_total": w_total,
                }
            elif isinstance(item, dict):
                record = item
            else:
                raise ValueError(f"Record {idx} must be object or array")

            device_id = record.get("device_id")
            if not device_id or not isinstance(device_id, str):
                raise ValueError(f"Record {idx} missing device_id")

            ts_ms = record.get("ts_ms")
            ts_iso = record.get("ts")
            if ts_ms is not None:
                try:
                    ts_ms_int = int(ts_ms)
                except (TypeError, ValueError):
                    raise ValueError(f"Record {idx} invalid ts_ms")
                dt_utc = datetime.fromtimestamp(ts_ms_int / 1000.0, tz=timezone.utc)
            else:
                dt_utc = _parse_iso_ts(ts_iso)
                if dt_utc is None:
                    raise ValueError(f"Record {idx} requires ts_ms or ts")
                ts_ms_int = int(dt_utc.timestamp() * 1000)

            e = _to_decimal(record.get("e"), "e")
            e_total = _to_decimal(record.get("e_total"), "e_total")
            w = _to_decimal(record.get("w"), "w")
            w_total = _to_decimal(record.get("w_total"), "w_total")

            iso_ts = dt_utc.isoformat().replace("+00:00", "Z")
            msg_hash = hashlib.sha1(f"{e}|{e_total}|{w}|{w_total}".encode("utf-8")).hexdigest()[:10]
            message_id = f"{device_id}:{ts_ms_int}:{msg_hash}"

            normalized.append({
                "device_id": device_id,
                "ts": dt_utc.replace(tzinfo=None),
                "ts_iso": iso_ts,
                "ts_ms": ts_ms_int,
                "e": e,
                "e_total": e_total,
                "w": w,
                "w_total": w_total,
                "message_id": message_id,
            })

        seen = set()
        deduped = []
        for rec in normalized:
            if rec["message_id"] in seen:
                continue
            seen.add(rec["message_id"])
            deduped.append(rec)
        return deduped

    # ─── ROOT ─────────────────────────────────────────────────────────────────

    @app.route("/", methods=["GET"])
    def index():
        """
        API Server root
        ---
        tags:
          - system
        summary: Confirm API server is running
        responses:
          200:
            description: Server is running
        """
        return jsonify({
            "message":   "API Server Running",
            "docs":      "/apidocs",
            "server_ip": Config.get_local_ip(),
        })

    # ─── SYSTEM ───────────────────────────────────────────────────────────────

    @app.route("/health", methods=["GET"])
    def get_health_simple():
        return {"status": "ok"}, 200

    @app.route("/api/health", methods=["GET"])
    def get_health():
        """
        Kiểm tra sức khoẻ hệ thống
        ---
        tags:
          - system
        summary: Health check endpoint
        responses:
          200:
            description: Server đang chạy bình thường
            schema:
              type: object
              properties:
                status:
                  type: string
                  example: healthy
                version:
                  type: string
                  example: "3.0"
                server_ip:
                  type: string
                  example: 192.168.1.100
                timestamp:
                  type: string
                  example: "2024-01-01 12:00:00"
        """
        return jsonify({
            "status":    "healthy",
            "version":   "3.0",
            "server_ip": Config.get_local_ip(),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })

    @app.route("/v1/ingest", methods=["POST"])
    def ingest_batch():
        """
        Ingest sensor telemetry batch
        ---
        tags:
          - data
        summary: Ingest one or many telemetry records
        consumes:
          - application/json
          - application/gzip
        parameters:
          - in: body
            name: body
            required: true
            schema:
              type: object
              properties:
                batch:
                  type: array
                  items:
                    type: object
                    properties:
                      device_id:
                        type: string
                        example: esp32_kitchen
                      ts_ms:
                        type: integer
                        example: 1775000000000
                      e:
                        type: number
                        example: 0.000812
                      e_total:
                        type: number
                        example: 12.5521
                      w:
                        type: number
                        example: 0.25
                      w_total:
                        type: number
                        example: 321.45
        responses:
          200:
            description: Ingest succeeded
            examples:
              application/json:
                - device_id: esp32_kitchen
                  ts: "2026-04-04T08:00:00Z"
                  e: 0.000812
                  e_total: 12.5521
                  w: 0.25
                  w_total: 321.45
          400:
            description: Invalid payload
        """
        raw = request.get_data()
        if not raw:
            return ("", 400)

        try:
            if request.headers.get("Content-Encoding", "").lower() == "gzip":
                raw = gzip.decompress(raw)
            payload = _json.loads(raw.decode("utf-8"))
        except Exception:
            payload = request.get_json(silent=True)

        try:
            records = normalize_ingest_payload(payload)
        except ValueError:
            return ("", 400)

        data_service.ingest_batch(records, client_ip=request.remote_addr or "0.0.0.0")

        response_items = [
            {
                "device_id": r["device_id"],
                "ts": r["ts_iso"],
                "e": float(r["e"]),
                "e_total": float(r["e_total"]),
                "w": float(r["w"]),
                "w_total": float(r["w_total"]),
            }
            for r in records
        ]

        if len(response_items) == 1 and isinstance(payload, dict) and "batch" not in payload:
            return jsonify(response_items[0])
        return jsonify(response_items)

    def _format_ts(value):
        if isinstance(value, datetime):
            if value.tzinfo is not None:
                return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
            return value.isoformat()
        if isinstance(value, str):
            dt = _parse_iso_ts(value)
            if dt is not None:
                return dt.isoformat().replace("+00:00", "Z")
            try:
                dt2 = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
                return dt2.isoformat()
            except ValueError:
                return value.replace(" ", "T")
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    @app.route("/v1/devices/<device_id>/latest", methods=["GET"])
    def v1_device_latest(device_id):
        records = data_service.get_history(device_id=device_id, limit=1)
        if not records:
            return ("", 404)
        r = records[0]
        e_total = r.get("electricity_total")
        if e_total is None:
            e_total = r.get("cumulative_electricity", 0.0)
        w_total = r.get("water_total")
        if w_total is None:
            w_total = r.get("cumulative_water", 0.0)
        response_item = {
            "device_id": r.get("device_id", device_id),
            "ts": format_ts(r.get("timestamp")),
            "e": r.get("electricity_delta", 0.0),
            "e_total": e_total,
            "w": r.get("water_delta", 0.0),
            "w_total": w_total,
        }
        return jsonify(response_item)

    @app.route("/v1/devices/<device_id>/history", methods=["GET"])
    def v1_device_history(device_id):
        limit = request.args.get("limit", 100, type=int)
        start_time = request.args.get("start_time")
        end_time = request.args.get("end_time")
        records = data_service.get_history(
            device_id=device_id,
            limit=limit,
            start_time=start_time,
            end_time=end_time,
        )
        response_items = []
        for r in records:
            e_total = r.get("electricity_total")
            if e_total is None:
                e_total = r.get("cumulative_electricity", 0.0)
            w_total = r.get("water_total")
            if w_total is None:
                w_total = r.get("cumulative_water", 0.0)
            response_items.append({
                "device_id": r.get("device_id", device_id),
                "ts": format_ts(r.get("timestamp")),
                "e": r.get("electricity_delta", 0.0),
                "e_total": e_total,
                "w": r.get("water_delta", 0.0),
                "w_total": w_total,
            })
        return jsonify(response_items)

    @app.route("/api/data", methods=["GET"])
    def get_system_data():
        """
        Lấy toàn bộ trạng thái hệ thống
        ---
        tags:
          - system
        summary: Get full system overview (devices, sensors, connections)
        responses:
          200:
            description: Snapshot trạng thái toàn hệ thống (bao gồm cumulative fields)
            schema:
              type: object
              properties:
                sensors:
                  type: object
                  description: Dict mapping device_id → sensor data (includes cumulative_electricity, cumulative_water)
                connections:
                  type: object
                  description: Dict mapping device_id → connection data
        """
        return jsonify(data_service.get_overview())

    @app.route("/api/current", methods=["GET"])
    def get_current_data():
        """Compatibility alias for clients expecting /api/current."""
        return jsonify(data_service.get_overview())

    @app.route("/api/history", methods=["GET"])
    def get_history():
        """
        Lấy lịch sử dữ liệu (tất cả hoặc theo thiết bị)
        ---
        tags:
          - data
        summary: Fetch DB history records, optionally filtered by device and time range
        parameters:
          - name: device_id
            in: query
            type: string
            required: false
            description: ID thiết bị cần lọc
          - name: limit
            in: query
            type: integer
            required: false
            default: 100
          - name: start_time
            in: query
            type: string
            required: false
            description: Start time (YYYY-MM-DD or YYYY-MM-DD HH:MM:SS)
          - name: end_time
            in: query
            type: string
            required: false
            description: End time (YYYY-MM-DD or YYYY-MM-DD HH:MM:SS)
        responses:
          200:
            description: Dữ liệu lịch sử (including cumulative snapshots)
            schema:
              type: array
              items:
                type: object
                properties:
                  timestamp:
                    type: string
                  electricity:
                    type: number
                  water:
                    type: number
        """
        device_id = request.args.get("device_id")
        limit     = request.args.get("limit", 100, type=int)
        start_time = request.args.get("start_time")
        end_time = request.args.get("end_time")
        try:
            records = data_service.get_history(
                device_id=device_id,
                limit=limit or 100,
                start_time=start_time,
                end_time=end_time,
            )
            return jsonify(records if records else [])
        except Exception as e:
            return jsonify({"status": "error", "message": f"Failed to load history: {e}"}), 500

    @app.route("/api/settings", methods=["GET"])
    def get_settings():
        """
        Lấy cấu hình hệ thống hiện tại
        ---
        tags:
          - settings
        summary: Return all global and per-device configuration
        responses:
          200:
            description: Cấu hình hệ thống
        """
        return jsonify(data_service.get_all_settings())

    @app.route("/api/settings", methods=["POST"])
    def update_settings():
        """
        Cập nhật cấu hình hệ thống
        ---
        tags:
          - settings
        summary: Update global or device-specific settings
        parameters:
          - in: body
            name: body
            required: true
            schema:
              type: object
              properties:
                device_id:
                  type: string
                  example: esp32_001
                elec_high:
                  type: number
                  example: 500
                elec_low:
                  type: number
                  example: 0
                water_high:
                  type: number
                  example: 200
                water_low:
                  type: number
                  example: 0
        responses:
          200:
            description: Cập nhật thành công
          400:
            description: Không có dữ liệu
        """
        body = request.json
        if not body:
            return jsonify({"status": "error", "message": "No config data provided"}), 400
        return jsonify(data_service.update_device_settings(body))

    # ─── AUTH ─────────────────────────────────────────────────────────────────

    @app.route("/api/auth/login", methods=["POST"])
    def login():
        """
        Đăng nhập hệ thống
        ---
        tags:
          - auth
        summary: Authenticate user and receive a token
        parameters:
          - in: body
            name: body
            required: true
            schema:
              type: object
              required:
                - username
                - password
              properties:
                username:
                  type: string
                  example: a
                password:
                  type: string
                  example: "1"
        responses:
          200:
            description: Đăng nhập thành công, trả về token
          400:
            description: Thiếu thông tin đăng nhập
          401:
            description: Sai username hoặc password
        """
        body = request.json
        if not body:
            return jsonify({"status": "error", "message": "Missing credentials"}), 400
        username = body.get("username")
        password = body.get("password")
        if username == "a" and password == "1":
            return jsonify({"status": "success", "token": "fake-jwt-token-123", "message": "Login OK"})
        return jsonify({"status": "error", "message": "Invalid username or password"}), 401

    # ─── DEVICES ──────────────────────────────────────────────────────────────

    @app.route("/api/devices", methods=["GET"])
    def get_devices():
        """
        Lấy danh sách thiết bị đang kết nối
        ---
        tags:
          - devices
        summary: List all active IoT devices
        responses:
          200:
            description: Danh sách thiết bị
            schema:
              type: array
              items:
                type: object
                properties:
                  device_id:
                    type: string
                    example: esp32_001
                  status:
                    type: string
                    example: Online
                  is_online:
                    type: boolean
                    example: true
                  last_update:
                    type: string
                    example: "2024-01-01 12:00:00"
        """
        return jsonify(data_service.get_active_devices())

    @app.route("/api/devices/<device_id>", methods=["GET"])
    def get_device(device_id):
        """
        Lấy thông tin chi tiết của một thiết bị
        ---
        tags:
          - devices
        summary: Get full device detail (sensor + cumulative + connection + alerts)
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
        responses:
          200:
            description: Thông tin chi tiết thiết bị (bao gồm cumulative_electricity, cumulative_water)
          404:
            description: Thiết bị không tồn tại
        """
        data = data_service.get_device_detail(device_id)
        if data:
            return jsonify(data)
        return jsonify({"status": "error", "message": f"Device {device_id} not found"}), 404

    @app.route("/api/devices/<device_id>/latest", methods=["GET"])
    def get_device_latest(device_id):
        """
        Lấy dữ liệu sensor mới nhất của thiết bị
        ---
        tags:
          - devices
        summary: Get latest sensor reading for a device (includes cumulative fields)
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
        responses:
          200:
            description: Dữ liệu sensor hiện tại (điện năng, nước, cumulative v.v.)
            schema:
              type: object
              properties:
                device_id:
                  type: string
                electricity:
                  type: number
                water:
                  type: number
                timestamp:
                  type: string
                status:
                  type: string
          404:
            description: Thiết bị không tồn tại
        """
        data = data_service.get_device_detail(device_id)
        if data and "sensor" in data:
            return jsonify(data["sensor"])
        return jsonify({"status": "error", "message": f"Device {device_id} not found"}), 404

    @app.route("/api/devices/<device_id>/history", methods=["GET"])
    def get_device_history(device_id):
        """
        Lấy lịch sử dữ liệu của một thiết bị cụ thể
        ---
        tags:
          - devices
        summary: Get RAM history records for a single device (includes cumulative snapshots)
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
          - name: limit
            in: query
            type: integer
            required: false
            default: 100
        responses:
          200:
            description: Mảng lịch sử dữ liệu
        """
        limit = request.args.get("limit", 100, type=int)
        start_time = request.args.get("start_time")
        end_time = request.args.get("end_time")
        return jsonify(data_service.get_history(device_id=device_id, limit=limit, start_time=start_time, end_time=end_time))

    @app.route("/api/devices/<device_id>/alerts", methods=["GET"])
    def get_device_alerts(device_id):
        """
        Lấy danh sách cảnh báo gần đây của thiết bị
        ---
        tags:
          - anomaly
        summary: Get recent alerts for a device
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
        responses:
          200:
            description: Mảng các cảnh báo
          404:
            description: Thiết bị không tồn tại
        """
        data = data_service.get_device_detail(device_id)
        if data and "sensor" in data:
            return jsonify(data["sensor"].get("alerts", []))
        return jsonify({"status": "error", "message": f"Device {device_id} not found"}), 404

    @app.route("/api/devices/<device_id>/settings", methods=["POST"])
    def update_device_settings_path(device_id):
        """
        Cập nhật cài đặt ngưỡng cảnh báo cho thiết bị
        ---
        tags:
          - devices
        summary: Update alert thresholds for a specific device
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
          - in: body
            name: body
            required: true
            schema:
              type: object
              properties:
                elec_high:
                  type: number
                  example: 500
                elec_low:
                  type: number
                  example: 0
                water_high:
                  type: number
                  example: 200
                water_low:
                  type: number
                  example: 0
        responses:
          200:
            description: Cập nhật thành công
        """
        body = request.json or {}
        body["device_id"] = device_id
        return jsonify(data_service.update_device_settings(body))

    @app.route("/api/alerts/config", methods=["POST"])
    def update_alert_config():
        """
        Compatibility endpoint used by existing frontend code.
        Accepts either device-specific config (device_id provided) or global config.
        """
        body = request.json or {}
        if not body:
            return jsonify({"status": "error", "message": "No config data provided"}), 400
        return jsonify(data_service.update_device_settings(body))

    # ─── CUMULATIVE ───────────────────────────────────────────────────────────

    @app.route("/api/cumulative", methods=["GET"])
    def get_cumulative():
        """
        Lấy tổng tích lũy điện và nước của tất cả thiết bị
        ---
        tags:
          - cumulative
        summary: Get cumulative electricity and water usage for all devices
        responses:
          200:
            description: Danh sách tích lũy theo thiết bị
            schema:
              type: array
              items:
                type: object
                properties:
                  device_id:
                    type: string
                    example: esp32_001
                  cumulative_electricity:
                    type: number
                    example: 1250.45
                    description: Tổng điện năng tích lũy (kWh)
                  cumulative_water:
                    type: number
                    example: 3820.1
                    description: Tổng nước tích lũy (L)
                  last_electricity:
                    type: number
                    example: 102.3
                  last_water:
                    type: number
                    example: 45.6
                  is_online:
                    type: boolean
                  last_update:
                    type: string
        """
        return jsonify(data_service.get_cumulative_summary())

    @app.route("/api/cumulative/<device_id>", methods=["GET"])
    def get_cumulative_device(device_id):
        """
        Lấy tổng tích lũy điện và nước của một thiết bị cụ thể
        ---
        tags:
          - cumulative
        summary: Get cumulative electricity and water for a single device
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
        responses:
          200:
            description: Dữ liệu tích lũy của thiết bị
          404:
            description: Thiết bị không tìm thấy
        """
        data = data_service.get_cumulative_by_device(device_id)
        if data:
            return jsonify(data)
        return jsonify({"status": "error", "message": f"Device {device_id} not found"}), 404

    # ─── AGGREGATION ──────────────────────────────────────────────────────────

    @app.route("/api/aggregation", methods=["GET"])
    def get_aggregation():
        """
        Lấy dữ liệu tổng hợp theo giờ hoặc ngày
        ---
        tags:
          - aggregation
        summary: Get hourly or daily electricity/water usage totals
        parameters:
          - name: period
            in: query
            type: string
            enum: [hourly, daily]
            default: hourly
            required: false
            description: Chu kỳ tổng hợp
          - name: device_id
            in: query
            type: string
            required: false
            description: Lọc theo thiết bị (bỏ trống = tất cả)
        responses:
          200:
            description: Mảng các bucket tổng hợp
            schema:
              type: array
              items:
                type: object
                properties:
                  bucket:
                    type: string
                    example: "2026-03-20 14:00"
                  device_id:
                    type: string
                    example: esp32_001
                  total_electricity:
                    type: number
                    example: 2.5
                    description: Tổng điện tiêu thụ trong chu kỳ (kWh)
                  total_water:
                    type: number
                    example: 80.0
                    description: Tổng nước tiêu thụ trong chu kỳ (L)
                  readings:
                    type: integer
                    example: 36
        """
        period    = request.args.get("period", "hourly")
        device_id = request.args.get("device_id")
        if period not in ("hourly", "daily"):
            return jsonify({"status": "error", "message": "period must be 'hourly' or 'daily'"}), 400
        return jsonify(data_service.get_aggregation(device_id=device_id, period=period))

    @app.route("/api/devices/<device_id>/period-delta", methods=["GET"])
    def get_period_delta(device_id):
        """Sum of electricity/water deltas for device within [start, end]."""
        from datetime import datetime as _dt
        start = request.args.get("start")
        end = request.args.get("end")
        if not start or not end:
            return jsonify({"status": "error", "message": "start and end required (YYYY-MM-DD or ISO)"}), 400
        try:
            def _parse(s):
                try:
                    return _dt.fromisoformat(s)
                except Exception:
                    return _dt.strptime(s, "%Y-%m-%d")
            start_dt = _parse(start)
            end_dt = _parse(end)
        except Exception as e:
            return jsonify({"status": "error", "message": f"invalid date: {e}"}), 400
        result = data_service.get_period_delta(device_id, start_dt, end_dt)
        return jsonify(result)

    # ─── EXPORT ───────────────────────────────────────────────────────────────

    _ML_COLUMNS = [
        "timestamp", "device_id",
        "electricity", "water",
        "delta_electricity", "delta_water",
        "cumulative_electricity", "cumulative_water",
    ]

    @app.route("/api/export/json", methods=["GET"])
    def export_json():
        """
        Xuất toàn bộ lịch sử cảm biến dưới dạng JSON (AI-training ready)
        ---
        tags:
          - export
        summary: Download full sensor history as JSON array (includes cumulative & delta fields)
        parameters:
          - name: device_id
            in: query
            type: string
            required: false
            description: Lọc theo thiết bị (bỏ trống = tất cả)
          - name: limit
            in: query
            type: integer
            required: false
            description: Số bản ghi tối đa
        produces:
          - application/json
        responses:
          200:
            description: |
              JSON array với đầy đủ các trường:
              [{timestamp, device_id, electricity, water,
                delta_electricity, delta_water,
                cumulative_electricity, cumulative_water}, ...]
        """
        device_id = request.args.get("device_id")
        limit     = request.args.get("limit", None, type=int)
        records   = data_service.get_ml_records(device_id=device_id, limit=limit)

        output   = _json.dumps(records, ensure_ascii=False, indent=2)
        response = Response(output, mimetype="application/json")
        response.headers["Content-Disposition"] = "attachment; filename=sensor_export.json"
        return response

    @app.route("/api/export/csv", methods=["GET"])
    def export_csv():
        """
        Xuất toàn bộ lịch sử cảm biến dưới dạng CSV (AI-training ready)
        ---
        tags:
          - export
        summary: Download full sensor history as CSV (includes cumulative & delta columns)
        parameters:
          - name: device_id
            in: query
            type: string
            required: false
            description: Lọc theo thiết bị (bỏ trống = tất cả)
          - name: limit
            in: query
            type: integer
            required: false
            description: Số bản ghi tối đa
        produces:
          - text/csv
        responses:
          200:
            description: |
              CSV với 8 cột:
              timestamp,device_id,electricity,water,
              delta_electricity,delta_water,
              cumulative_electricity,cumulative_water
        """
        device_id = request.args.get("device_id")
        limit     = request.args.get("limit", None, type=int)
        records   = data_service.get_ml_records(device_id=device_id, limit=limit)

        si     = io.StringIO()
        writer = csv.writer(si)
        writer.writerow(_ML_COLUMNS)

        if not records:
            writer.writerow(["No data available"] + [""] * (len(_ML_COLUMNS) - 1))
        else:
            for rec in records:
                writer.writerow([rec.get(col, 0) for col in _ML_COLUMNS])

        response = Response(si.getvalue(), mimetype="text/csv; charset=utf-8")
        response.headers["Content-Disposition"] = "attachment; filename=sensor_export.csv"
        return response

    # ─── OTA ──────────────────────────────────────────────────────────────────

    ota_service = getattr(data_service, "ota_service", None)

    @app.route("/api/ota/download/<filename>", methods=["GET"])
    def ota_download(filename):
        """
        Tải xuống firmware binary (yêu cầu signed token hợp lệ).
        ---
        tags:
          - OTA
        summary: Download firmware binary với signed token
        description: |
          Endpoint phục vụ file `.bin` cho ESP32 tải trong quá trình OTA.
          Token được sinh tự động bởi server và đính kèm trong MQTT command.
          **Token có TTL** (mặc định 30 phút) — không tái sử dụng sau khi hết hạn.
        parameters:
          - name: filename
            in: path
            type: string
            required: true
            example: esp32_kitchen_v20260509.1430.1.bin
            description: Tên file firmware (không chứa path separator)
          - name: token
            in: query
            type: string
            required: true
            example: "1746800000.abcdef1234..."
            description: HMAC-SHA256 signed token (sinh bởi server)
        produces:
          - application/octet-stream
        responses:
          200:
            description: Binary firmware file
          403:
            description: Token không hợp lệ hoặc đã hết hạn
          404:
            description: Firmware không tìm thấy
        """
        token = request.args.get("token", "")
        release = ota_registry.find_release(filename)
        if not release:
            return jsonify({"ok": False, "error": "release not found"}), 404
        if not verify_signed_token(release["device_id"], filename, token):
            return jsonify({"ok": False, "error": "invalid or expired token"}), 403

        fw_dir = str(Config.FIRMWARE_DIR)
        if not os.path.exists(os.path.join(fw_dir, filename)):
            return jsonify({"ok": False, "error": "file missing"}), 404
        return send_from_directory(fw_dir, filename, mimetype="application/octet-stream", as_attachment=True)

    @app.route("/api/devices/<device_id>/retrain-deploy", methods=["POST"])
    def retrain_deploy(device_id):
        """
        Kích hoạt pipeline Retrain → Build → Release → OTA (bất đồng bộ).
        ---
        tags:
          - OTA
        summary: "Khởi động pipeline Retrain + OTA (trả về ngay, chạy nền)"
        description: |
          Trả về HTTP **202 Accepted** kèm `deployment_id` ngay lập tức.
          Pipeline chạy hoàn toàn nền; theo dõi tiến độ bằng cách poll
          `GET /api/ota/deployments/{deployment_id}`.

          **Các bước pipeline:**
          1. `TRAINING` — Train SVM từ lịch sử sensor, xuất `anomaly_rules.h`
          2. `BUILDING` — PlatformIO compile firmware ESP32 mới
          3. `RELEASING` — Đóng gói `.bin`, tính SHA-256, đăng ký release
          4. `NOTIFYING` — Gửi MQTT command `ota/command` tới ESP32
          5. `OTA_IN_PROGRESS` — ESP32 tải & flash firmware
          6. `OTA_SUCCESS` / `OTA_FAIL` — Kết quả cuối

          **Các lỗi có thể trả về (409):**
          - `OTA_FAIL_BLOCKED` — Device đang ở trạng thái OTA_FAIL; gọi
            `POST /api/devices/{device_id}/reset-status` trước.
          - `CONCURRENT_DEPLOYMENT` — Đã có pipeline khác đang chạy.
          - `RETRAIN_COOLDOWN` — Chưa đủ thời gian giữa 2 lần retrain.
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
            example: esp32_kitchen
          - in: body
            name: body
            required: false
            schema:
              type: object
              properties:
                history_limit:
                  type: integer
                  default: 1000
                  minimum: 100
                  maximum: 50000
                  description: Số records lịch sử sensor để train (tự động clamp vào [100, 50000])
                public_base_url:
                  type: string
                  description: "URL công khai ESP32 dùng để tải firmware. Mặc định: tự động từ request"
                  example: "http://192.168.1.4:5000"
        responses:
          202:
            description: Pipeline đã khởi động
            schema:
              type: object
              properties:
                ok:
                  type: boolean
                  example: true
                device_id:
                  type: string
                deployment_id:
                  type: string
                  example: dep_20260509_143000_ab12cd
                state:
                  type: string
                  example: TRAINING
                poll_url:
                  type: string
                  example: /api/ota/deployments/dep_20260509_143000_ab12cd
                message:
                  type: string
          409:
            description: Pipeline bị chặn (OTA_FAIL / concurrent / cooldown)
            schema:
              type: object
              properties:
                ok:
                  type: boolean
                  example: false
                error_code:
                  type: string
                  enum: [OTA_FAIL_BLOCKED, CONCURRENT_DEPLOYMENT, RETRAIN_COOLDOWN]
                error:
                  type: string
          503:
            description: OTA service chưa cấu hình
        """
        if ota_service is None:
            return jsonify({"ok": False, "error": "OTA service not configured"}), 503
        body = request.get_json(silent=True) or {}
        public_base = body.get("public_base_url") or ota_service.api_base_url or request.host_url.rstrip("/")
        history_limit = min(max(100, int(body.get("history_limit", 1000))), 50_000)
        result = ota_service.retrain_and_deploy(device_id, public_base, history_limit=history_limit)
        if not result.get("ok"):
            error_code = result.get("error_code", "")
            if error_code in ("OTA_FAIL_BLOCKED", "CONCURRENT_DEPLOYMENT", "RETRAIN_COOLDOWN"):
                return jsonify(result), 409
            return jsonify(result), 500
        return jsonify(result), 202

    @app.route("/api/devices/<device_id>/reset-status", methods=["POST"])
    def reset_device_status(device_id):
        """
        Xóa trạng thái OTA_FAIL để cho phép pipeline mới.
        ---
        tags:
          - OTA
        summary: Reset trạng thái device về ONLINE (xóa block OTA_FAIL)
        description: |
          Khi device ở trạng thái `OTA_FAIL`, toàn bộ pipeline mới bị chặn.
          Gọi endpoint này để reset về `ONLINE`, sau đó có thể:
          - Gọi `POST /api/devices/{device_id}/retrain-deploy` để deploy lại
          - Gọi `POST /api/devices/{device_id}/rollback` để rollback firmware cũ
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
            example: esp32_kitchen
        responses:
          200:
            description: Đã reset thành công
            schema:
              type: object
              properties:
                ok:
                  type: boolean
                  example: true
                device_id:
                  type: string
                old_status:
                  type: string
                  example: OTA_FAIL
                new_status:
                  type: string
                  example: ONLINE
                message:
                  type: string
          404:
            description: Device không tìm thấy trong registry
          503:
            description: OTA service chưa cấu hình
        """
        if ota_service is None:
            return jsonify({"ok": False, "error": "OTA service not configured"}), 503
        result = ota_service.reset_device_status(device_id)
        if not result.get("ok"):
            error_code = result.get("error_code", "")
            return jsonify(result), 404 if error_code == "DEVICE_NOT_FOUND" else 500
        return jsonify(result), 200

    @app.route("/api/devices/<device_id>/rollback", methods=["POST"])
    def rollback_device(device_id):
        """
        Rollback firmware ESP32 về phiên bản trước.
        ---
        tags:
          - OTA
        summary: Rollback firmware về phiên bản ổn định trước đó
        description: |
          Copy binary của release trước đó, đóng gói thành release mới, rồi gửi
          MQTT OTA command để ESP32 flash lại. Hoạt động ngay cả khi device
          đang ở trạng thái `OTA_FAIL` (không cần reset-status trước).

          **Yêu cầu:** Phải có ít nhất 2 releases trong registry cho device này.

          **Lỗi có thể trả về:**
          - `NO_PREVIOUS_VERSION` (404) — Chưa có firmware cũ hơn để rollback
          - `FIRMWARE_MISSING` (404) — File `.bin` của release cũ không còn trên disk
          - `CONCURRENT_DEPLOYMENT` (409) — Pipeline khác đang chạy
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
            example: esp32_kitchen
          - in: body
            name: body
            required: false
            schema:
              type: object
              properties:
                public_base_url:
                  type: string
                  description: URL công khai để ESP32 tải firmware
                  example: "http://192.168.1.4:5000"
        responses:
          200:
            description: Rollback đã được kích hoạt
            schema:
              type: object
              properties:
                ok:
                  type: boolean
                  example: true
                device_id:
                  type: string
                rollback_from:
                  type: string
                  example: v20260509.1430.2
                rollback_to:
                  type: string
                  example: v20260509.1430.3
                original_version:
                  type: string
                  example: v20260509.1430.1
                deployment_id:
                  type: string
                firmware_url:
                  type: string
                checksum:
                  type: string
          404:
            description: Không có firmware trước hoặc file bị mất
          409:
            description: Concurrent deployment đang chạy
          503:
            description: OTA service chưa cấu hình
        """
        if ota_service is None:
            return jsonify({"ok": False, "error": "OTA service not configured"}), 503
        body = request.get_json(silent=True) or {}
        public_base = body.get("public_base_url") or ota_service.api_base_url or request.host_url.rstrip("/")
        result = ota_service.rollback_to_previous(device_id, public_base)
        error_code = result.get("error_code", "")
        if result.get("ok"):
            status = 200
        elif error_code in ("NO_PREVIOUS_VERSION", "DEVICE_NOT_FOUND", "FIRMWARE_MISSING"):
            status = 404
        elif error_code in ("OTA_FAIL_BLOCKED", "CONCURRENT_DEPLOYMENT"):
            status = 409
        else:
            status = 500
        return jsonify(result), status

    @app.route("/api/devices/<device_id>/deployments", methods=["GET"])
    def device_deployments(device_id):
        """
        Xem lịch sử deployment và tất cả firmware releases của thiết bị.
        ---
        tags:
          - OTA
        summary: Lịch sử deployment và danh sách firmware releases
        description: |
          Trả về snapshot đầy đủ: thông tin device, phiên bản hiện tại,
          deployment mới nhất, và toàn bộ danh sách releases đã tạo.
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
            example: esp32_kitchen
        responses:
          200:
            description: Thông tin đầy đủ
            schema:
              type: object
              properties:
                device:
                  type: object
                  properties:
                    device_id:
                      type: string
                    status:
                      type: string
                      example: ONLINE
                    current_version:
                      type: string
                      example: v20260509.1430.1
                    last_trained_at:
                      type: string
                latest_version:
                  type: string
                latest_deployment:
                  type: object
                releases:
                  type: array
                  items:
                    type: object
                    properties:
                      release_id:
                        type: string
                      version:
                        type: string
                      file_name:
                        type: string
                      checksum_sha256:
                        type: string
                      size_bytes:
                        type: integer
                      created_at:
                        type: string
        """
        return jsonify({
            "device": ota_registry.get_device(device_id),
            "latest_version": ota_registry.get_latest_version(device_id),
            "latest_deployment": ota_registry.find_latest_deployment(device_id),
            "releases": list(ota_registry.list_releases(device_id)),
        })

    @app.route("/api/ota/deployments/<deployment_id>", methods=["GET"])
    def ota_deployment(deployment_id):
        """
        Xem chi tiết một deployment (dùng để poll tiến độ pipeline).
        ---
        tags:
          - OTA
        summary: "Chi tiết deployment theo ID (poll pipeline progress)"
        description: |
          Poll endpoint này sau khi gọi `POST /api/devices/{id}/retrain-deploy`
          hoặc `POST /api/test/retrain/{id}`.

          **State machine:**
          ```
          TRAINING → BUILDING → RELEASING → NOTIFYING → OTA_IN_PROGRESS
                                                               ↓           ↓
                                                         OTA_SUCCESS   OTA_FAIL
          ```

          **Gợi ý polling interval:** 3–5 giây trong giai đoạn BUILDING trở đi.
        parameters:
          - name: deployment_id
            in: path
            type: string
            required: true
            example: dep_20260509_143000_ab12cd
        responses:
          200:
            description: Chi tiết deployment
            schema:
              type: object
              properties:
                deployment_id:
                  type: string
                device_id:
                  type: string
                state:
                  type: string
                  enum: [TRAINING, BUILDING, RELEASING, NOTIFYING, OTA_IN_PROGRESS, OTA_SUCCESS, OTA_FAIL, ROLLING_BACK]
                  example: OTA_IN_PROGRESS
                started_at:
                  type: string
                  format: date-time
                finished_at:
                  type: string
                  format: date-time
                error_message:
                  type: string
                  description: Có giá trị khi state = OTA_FAIL
                release_id:
                  type: string
                events:
                  type: array
                  description: Timeline log chi tiết từng bước
                  items:
                    type: object
                    properties:
                      ts:
                        type: string
                      phase:
                        type: string
                        example: build
                      status:
                        type: string
                        example: start
          404:
            description: Deployment không tìm thấy
        """
        dep = ota_registry.get_deployment(deployment_id)
        if not dep:
            return jsonify({"ok": False, "error": "not found"}), 404
        return jsonify(dep)

    # ─── TEST ENDPOINTS ───────────────────────────────────────────────────────

    @app.route("/api/test/retrain/<device_id>", methods=["POST"])
    def test_retrain(device_id):
        """
        [TEST] Kích hoạt full pipeline: Train → Build → OTA
        ---
        tags:
          - test
        summary: "[TEST] Trigger retrain + build + OTA cho một thiết bị"
        description: |
          Khởi động toàn bộ pipeline ngay lập tức và trả về `deployment_id`.

          **Các bước pipeline:**
          1. `TRAINING` — Chạy SVM training, xuất `anomaly_rules.h`
          2. `BUILDING` — PlatformIO compile firmware mới
          3. `RELEASING` — Đóng gói firmware + sinh SHA-256 checksum
          4. `NOTIFYING` — Gửi MQTT command tới ESP32
          5. `OTA_IN_PROGRESS` — ESP32 tải + flash firmware
          6. `OTA_SUCCESS` / `OTA_FAIL` — Kết quả cuối

          Sau khi nhận được `deployment_id`, dùng **[TEST] Xem trạng thái** để theo dõi tiến độ.

          **Lưu ý:** Nếu device đang ở trạng thái `OTA_FAIL`, gọi
          `POST /api/devices/{device_id}/reset-status` trước.
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
            example: esp32_kitchen
            description: ID của thiết bị ESP32
          - in: body
            name: body
            required: false
            schema:
              type: object
              properties:
                history_limit:
                  type: integer
                  default: 1000
                  description: Số bản ghi lịch sử dùng để train (tối thiểu 100; tự động clamp nếu nhỏ hơn)
                use_sample_data:
                  type: boolean
                  default: false
                  description: "Dùng dữ liệu tổng hợp thay vì API — hữu ích khi DB chưa có sensor data"
                public_base_url:
                  type: string
                  description: "URL công khai để ESP32 tải firmware (mặc định: tự động lấy từ request)"
                  example: "http://192.168.1.4:5000"
        responses:
          202:
            description: Pipeline đã khởi động (chạy nền)
            schema:
              type: object
              properties:
                ok:
                  type: boolean
                  example: true
                deployment_id:
                  type: string
                  example: dep_20260509_143000_ab12cd
                state:
                  type: string
                  example: TRAINING
                poll_url:
                  type: string
                  example: /api/ota/deployments/dep_20260509_143000_ab12cd
                message:
                  type: string
          409:
            description: Bị chặn (OTA_FAIL hoặc đang có deployment khác đang chạy)
          503:
            description: OTA service chưa được cấu hình
        """
        if ota_service is None:
            return jsonify({"ok": False, "error": "OTA service not configured"}), 503

        body = request.get_json(silent=True) or {}
        public_base = body.get("public_base_url") or ota_service.api_base_url or request.host_url.rstrip("/")
        history_limit = max(100, int(body.get("history_limit", 1000)))
        use_sample_data = bool(body.get("use_sample_data", False))

        result = ota_service.retrain_and_deploy(
            device_id, public_base,
            history_limit=history_limit,
            use_sample_data=use_sample_data,
        )
        if not result.get("ok"):
            error_code = result.get("error_code", "")
            if error_code in ("OTA_FAIL_BLOCKED", "CONCURRENT_DEPLOYMENT", "RETRAIN_COOLDOWN"):
                return jsonify(result), 409
            return jsonify(result), 500
        return jsonify(result), 202

    @app.route("/api/test/status/<device_id>", methods=["GET"])
    def test_status(device_id):
        """
        [TEST] Xem trạng thái OTA đầy đủ của thiết bị
        ---
        tags:
          - test
        summary: "[TEST] Trạng thái OTA + deployment log chi tiết"
        description: |
          Trả về snapshot đầy đủ gồm:
          - Thông tin thiết bị (version, trạng thái)
          - Deployment mới nhất và tất cả events/log
          - Danh sách firmware releases đã release
          - Hướng dẫn bước tiếp theo tuỳ theo trạng thái hiện tại

          **Dùng endpoint này để poll tiến độ** sau khi gọi
          `POST /api/test/retrain/{device_id}`.
        parameters:
          - name: device_id
            in: path
            type: string
            required: true
            example: esp32_kitchen
        responses:
          200:
            description: Trạng thái đầy đủ
            schema:
              type: object
              properties:
                device:
                  type: object
                  properties:
                    device_id:
                      type: string
                    status:
                      type: string
                      example: OTA_IN_PROGRESS
                    current_version:
                      type: string
                      example: v0.0.0.0
                    last_trained_at:
                      type: string
                latest_deployment:
                  type: object
                  properties:
                    deployment_id:
                      type: string
                    state:
                      type: string
                    started_at:
                      type: string
                    finished_at:
                      type: string
                    error_message:
                      type: string
                    events:
                      type: array
                releases:
                  type: array
                next_action:
                  type: string
                  description: Gợi ý hành động tiếp theo
        """
        device = ota_registry.get_device(device_id)
        latest_dep = ota_registry.find_latest_deployment(device_id)
        releases = list(ota_registry.list_releases(device_id))

        device_status = (device or {}).get("status", "UNKNOWN")
        dep_state = (latest_dep or {}).get("state", "")

        # Gợi ý hành động tiếp theo
        if device_status == "OTA_FAIL":
            next_action = (
                f"Device đang bị kẹt OTA_FAIL. "
                f"Gọi POST /api/devices/{device_id}/reset-status để xoá, "
                f"sau đó thử lại POST /api/test/retrain/{device_id}."
            )
        elif dep_state in ("TRAINING", "BUILDING", "RELEASING", "NOTIFYING", "OTA_IN_PROGRESS"):
            next_action = (
                f"Pipeline đang chạy (state={dep_state}). "
                f"Tiếp tục poll GET /api/test/status/{device_id} mỗi 5 giây."
            )
        elif dep_state == "OTA_SUCCESS":
            next_action = "OTA thành công! Firmware đã được cập nhật."
        elif not latest_dep:
            next_action = f"Chưa có deployment nào. Gọi POST /api/test/retrain/{device_id} để bắt đầu."
        else:
            next_action = f"Gọi POST /api/test/retrain/{device_id} để bắt đầu pipeline mới."

        return jsonify({
            "device": device or {"device_id": device_id, "status": "NOT_REGISTERED"},
            "latest_deployment": latest_dep,
            "releases_count": len(releases),
            "releases": releases[-3:] if releases else [],
            "next_action": next_action,
        })
