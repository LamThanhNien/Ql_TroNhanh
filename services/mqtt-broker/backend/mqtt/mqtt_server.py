import socket
import threading
import time
import json
from queue import Queue, Empty, Full
from datetime import datetime
from decimal import Decimal, InvalidOperation

from config.config import Config
from models.models import SensorData, DeviceConnection
from mqtt.protocol import (
    parse_client_id,
    parse_connect,
    parse_publish,
    parse_subscribe,
    extract_packets,
    CONNACK,
    PINGRESP,
    build_puback,
    build_suback,
    build_publish,
)
from services.mqtt_auth import authenticate
from mqtt.discovery import MDNSService, UDPDiscoveryListener
from config.device_config import config_manager

try:
    from database.db import get_session
    from repository.sensor_repository import (
        save_reading as _db_save_reading,
        save_readings_batch as _db_save_readings_batch,
    )
    _DB_ENABLED = True
except ImportError as _e:
    _DB_ENABLED = False
    print(f"[DB][WARN] Persistent storage not available: {_e}")


class MQTTServer:
    """MQTT TCP server for ESP32 sensor devices with queue-based ingestion and ACK flow."""

    INGEST_QUEUE_MAX = 10000
    INGEST_BATCH_SIZE = 200
    INGEST_FLUSH_MS = 250
    INGEST_WORKERS = 2

    def __init__(self):
        self.sensor_data = {}
        self.connections = {}
        self.client_sockets = {}
        self.device_sockets = {}
        self.topic_subscribers = {}

        self.total_messages = 0
        self.start_time = datetime.now()
        self.is_running = True
        self._lock = threading.Lock()
        self._socket_send_lock = threading.Lock()

        # Legacy separate-topic support
        self._pending = {}
        self._last_totals = {}

        self._ingest_queue = Queue(maxsize=self.INGEST_QUEUE_MAX)
        self.ota_service = None

        self.mdns = MDNSService()
        self.mdns.start()

        self.udp = UDPDiscoveryListener()
        self.udp.start(is_running_flag=lambda: self.is_running)

        for i in range(self.INGEST_WORKERS):
            threading.Thread(target=self._ingest_worker, name=f"ingest-worker-{i}", daemon=True).start()

        threading.Thread(target=self._cleanup_loop, daemon=True).start()
        print("MQTT server initialized")

    def ingest_readings(self, records, client_ip="0.0.0.0"):
        """Inject readings from HTTP/API ingest into the in-memory runtime."""
        if not records:
            return
        with self._lock:
            for rec in records:
                device_id = rec.get("device_id")
                if not device_id:
                    continue

                if device_id not in self.sensor_data:
                    self.sensor_data[device_id] = SensorData(device_id)
                if device_id not in self.connections:
                    self.connections[device_id] = DeviceConnection(device_id, client_ip)

                self.connections[device_id].touch()
                self.connections[device_id].is_active = True

                e_delta = rec.get("e", 0)
                w_delta = rec.get("w", 0)
                self.sensor_data[device_id].update_reading(e_delta, w_delta)

    def start(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            sock.bind((Config.HOST, Config.MQTT_PORT))
            sock.listen(20)
            ip = Config.get_local_ip()
            print(f"MQTT listening on {ip}:{Config.MQTT_PORT}")
            print(f"Dashboard: http://{ip}:{5500}")

            while self.is_running:
                try:
                    client_sock, addr = sock.accept()
                    threading.Thread(target=self._handle_client, args=(client_sock, addr), daemon=True).start()
                except Exception as e:
                    if self.is_running:
                        print(f"Accept error: {e}")
        except Exception as e:
            print(f"Server start failed: {e}")
        finally:
            sock.close()

    def stop(self):
        self.is_running = False
        self.mdns.stop()
        self.udp.stop()
        print("MQTT server stopped")

    def _safe_send(self, client_sock, payload: bytes) -> bool:
        if not client_sock:
            return False
        try:
            with self._socket_send_lock:
                client_sock.sendall(payload)
            return True
        except Exception:
            return False

    def _to_decimal(self, value, default="0"):
        try:
            return Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            return Decimal(default)

    def _handle_client(self, client_sock, addr):
        client_ip = addr[0]
        device_id = None

        try:
            client_sock.settimeout(15.0)
            data = client_sock.recv(1024)

            if not data or len(data) < 10 or data[0] != 0x10:
                client_sock.close()
                return

            parsed = parse_connect(data)
            if parsed is None:
                # Malformed CONNECT — fall back to legacy client-id extraction
                device_id = parse_client_id(data) or f"esp32_{client_ip.replace('.', '_')}"
            else:
                device_id = parsed["client_id"] or f"esp32_{client_ip.replace('.', '_')}"

            if Config.REQUIRE_MQTT_AUTH:
                username = parsed["username"] if parsed else None
                password = parsed["password"] if parsed else None
                if not authenticate(username, password):
                    self._safe_send(client_sock, b"\x20\x02\x00\x05")
                    client_sock.close()
                    return

            print(f"[CONNECT] {device_id} from {client_ip}")

            self._safe_send(client_sock, CONNACK)

            with self._lock:
                self.client_sockets[addr] = device_id
                self.device_sockets[device_id] = client_sock

                if device_id not in self.sensor_data:
                    self.sensor_data[device_id] = SensorData(device_id)

                if device_id not in self.connections:
                    self.connections[device_id] = DeviceConnection(device_id, client_ip)
                self.connections[device_id].touch()
                self.connections[device_id].is_active = True
                self.sensor_data[device_id].update_status(f"Connected from {client_ip}")

            self._read_loop(client_sock, addr, device_id)

        except socket.timeout:
            pass
        except Exception as e:
            print(f"Client error ({client_ip}): {e}")
        finally:
            self._disconnect(addr, client_sock)
            try:
                client_sock.close()
            except Exception:
                pass

    def _read_loop(self, client_sock, addr, device_id):
        recv_buffer = b""
        client_ip = addr[0]

        while self.is_running:
            try:
                chunk = client_sock.recv(2048)
                if not chunk:
                    break

                recv_buffer += chunk
                packets, recv_buffer = extract_packets(recv_buffer)

                for packet in packets:
                    keep_running = self._handle_packet(packet, client_sock, device_id, client_ip)
                    if not keep_running:
                        return

                with self._lock:
                    if device_id in self.connections:
                        self.connections[device_id].touch()

            except socket.timeout:
                continue
            except Exception as e:
                print(f"Read error ({device_id}): {e}")
                break

    def _handle_packet(self, packet: bytes, client_sock, device_id: str, client_ip: str) -> bool:
        if not packet:
            return True

        packet_type = (packet[0] >> 4) & 0x0F

        if packet_type == 3:  # PUBLISH
            parsed = parse_publish(packet)
            if not parsed:
                return True

            self._handle_publish(parsed, device_id, client_ip)
            if parsed.get("qos") == 1 and parsed.get("packet_id"):
                self._safe_send(client_sock, build_puback(parsed["packet_id"]))
            return True

        if packet_type == 8:  # SUBSCRIBE
            parsed = parse_subscribe(packet)
            if not parsed:
                return True

            packet_id, topics = parsed
            with self._lock:
                for topic, _qos in topics:
                    self.topic_subscribers.setdefault(topic, set()).add(device_id)
            self._safe_send(client_sock, build_suback(packet_id, [0x00] * len(topics)))
            return True

        if packet_type == 12:  # PINGREQ
            self._safe_send(client_sock, PINGRESP)
            return True

        if packet_type == 14:  # DISCONNECT
            return False

        return True

    def _queue_for_db(self, record: dict):
        if not _DB_ENABLED:
            return

        try:
            self._ingest_queue.put(record, timeout=1.0)
        except Full:
            print("[INGEST][WARN] Queue full, falling back to direct write")
            self._store_and_ack_single(record)

    def _handle_publish(self, parsed_publish: dict, device_id: str, client_ip: str):
        self.total_messages += 1

        with self._lock:
            if device_id not in self.sensor_data:
                self.sensor_data[device_id] = SensorData(device_id)
            if device_id not in self.connections:
                self.connections[device_id] = DeviceConnection(device_id, client_ip)
            self.connections[device_id].touch()
            self.connections[device_id].is_active = True

        topic = parsed_publish["topic"]
        payload_bytes = parsed_publish["payload"]
        payload_str = payload_bytes.decode("utf-8", errors="ignore") if isinstance(payload_bytes, (bytes, bytearray)) else str(payload_bytes)

        topic_lower = topic.lower()
        print(f"[MQTT] RX topic={topic} payload={payload_str}")

        if "/ota/status" in topic_lower:
            try:
                data = json.loads(payload_str) if payload_str else {}
            except Exception:
                data = {"raw": payload_str}
            parts = topic.split("/")
            ota_device = parts[1] if len(parts) >= 3 and parts[0] == "device" else data.get("device_id", device_id)
            if self.ota_service is not None:
                try:
                    self.ota_service.handle_status_message(ota_device, data)
                except Exception as e:
                    print(f"[OTA][ERROR] status handler failed: {e}")
            return

        # JSON unified data payload
        if ("data" in topic_lower or "sensor" in topic_lower) and "{" in payload_str:
            try:
                data = json.loads(payload_str)

                dev_id = data.get("device_id", device_id)
                msg_id = data.get("message_id")

                ts_int = data.get("timestamp")
                dt_obj = None
                if ts_int is not None:
                    try:
                        ts_val = int(ts_int)
                        if ts_val > 0:
                            dt_obj = datetime.fromtimestamp(ts_val)
                    except (ValueError, OSError, OverflowError):
                        pass
                
                if dt_obj is None:
                    dt_obj = datetime.now()

                if not msg_id:
                    msg_id = f"{dev_id}:{int(dt_obj.timestamp() * 1000)}"

                e_delta = self._to_decimal(data.get("electricity_delta", "0"))
                w_delta = self._to_decimal(data.get("water_delta", "0"))
                e_total = data.get("electricity_total")
                w_total = data.get("water_total")
                e_total = self._to_decimal(e_total) if e_total is not None else None
                w_total = self._to_decimal(w_total) if w_total is not None else None
                anomaly = data.get("anomaly") if isinstance(data.get("anomaly"), dict) else None

                with self._lock:
                    if dev_id not in self.sensor_data:
                        self.sensor_data[dev_id] = SensorData(dev_id)
                    self.sensor_data[dev_id].update_reading(e_delta, w_delta, anomaly=anomaly)
                    if "status" in data:
                        self.sensor_data[dev_id].update_status(data["status"])

                record = {
                    "device_id": dev_id,
                    "e": e_delta,
                    "w": w_delta,
                    "message_id": msg_id,
                    "ts": dt_obj,
                    "e_total": e_total,
                    "w_total": w_total,
                    "ack_topic": f"{dev_id}/ack",
                }
                self._queue_for_db(record)

            except json.JSONDecodeError:
                print(f"[{device_id}] invalid JSON data: {payload_str}")
            except Exception as e:
                print(f"[{device_id}] error parsing payload: {e}")

        # Legacy separate topics
        elif "/sensor/electricity" in topic_lower or "/sensor/water" in topic_lower:
            try:
                parts = topic.split("/")
                dev_id = parts[0] if parts else device_id
                ts = datetime.now()

                value = self._to_decimal(payload_str.strip())
                is_elec = topic_lower.endswith("/sensor/electricity") or "electricity" in topic_lower
                is_water = topic_lower.endswith("/sensor/water") or "water" in topic_lower

                with self._lock:
                    pending = self._pending.setdefault(dev_id, {"e": None, "w": None, "ts_e": None, "ts_w": None})
                    if is_elec:
                        pending["e"] = value
                        pending["ts_e"] = ts
                    elif is_water:
                        pending["w"] = value
                        pending["ts_w"] = ts

                    e_val = pending["e"]
                    w_val = pending["w"]

                if e_val is not None and w_val is not None:
                    with self._lock:
                        last = self._last_totals.setdefault(dev_id, {"total_e": None, "total_w": None})
                        last_e = last["total_e"]
                        last_w = last["total_w"]
                        delta_e = e_val if last_e is None else (e_val - last_e)
                        delta_w = w_val if last_w is None else (w_val - last_w)
                        if delta_e < 0:
                            delta_e = Decimal("0")
                        if delta_w < 0:
                            delta_w = Decimal("0")
                        last["total_e"] = e_val
                        last["total_w"] = w_val

                        if dev_id not in self.sensor_data:
                            self.sensor_data[dev_id] = SensorData(dev_id)
                        self.sensor_data[dev_id].update_reading(delta_e, delta_w)

                        pending["e"] = None
                        pending["w"] = None
                        pending["ts_e"] = None
                        pending["ts_w"] = None

                    msg_id = f"{dev_id}-{int(time.time() * 1000)}-{self.total_messages}"
                    record = {
                        "device_id": dev_id,
                        "e": delta_e,
                        "w": delta_w,
                        "message_id": msg_id,
                        "ts": ts,
                        "e_total": e_val,
                        "w_total": w_val,
                        "ack_topic": f"{dev_id}/ack",
                    }
                    self._queue_for_db(record)
            except Exception as e:
                print(f"[MQTT][ERROR] Failed to parse/save scalar payload: {e}")

        elif "status" in topic_lower:
            with self._lock:
                if device_id in self.sensor_data:
                    self.sensor_data[device_id].update_status(payload_str)
            print(f"[{device_id}] status: {payload_str}")

    def set_ota_service(self, ota_service):
        self.ota_service = ota_service

    def publish_to_device(self, device_id: str, topic: str, payload) -> bool:
        """Publish QoS0 packet to specific device via its active MQTT socket."""
        if isinstance(payload, str):
            payload_bytes = payload.encode("utf-8")
        elif isinstance(payload, (bytes, bytearray)):
            payload_bytes = bytes(payload)
        else:
            payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        packet = build_publish(topic, payload_bytes, qos=0)
        with self._lock:
            sock = self.device_sockets.get(device_id)
        if not sock:
            return False
        return self._safe_send(sock, packet)

    def _publish_ack(self, device_id: str, ack_topic: str, message_id: str, status: str):
        payload = json.dumps({
            "device_id": device_id,
            "message_id": message_id,
            "status": status,
            "server_ts": int(time.time()),
        }, separators=(",", ":"))

        packet = build_publish(ack_topic, payload.encode("utf-8"), qos=0)

        with self._lock:
            sock = self.device_sockets.get(device_id)

        if not sock:
            return False
        return self._safe_send(sock, packet)

    def _store_and_ack_single(self, record: dict):
        if not _DB_ENABLED:
            return

        s = None
        try:
            s = get_session()
            status = _db_save_reading(
                s,
                record["device_id"],
                record["e"],
                record["w"],
                record["message_id"],
                timestamp=record.get("ts"),
                electricity_total=record.get("e_total"),
                water_total=record.get("w_total"),
                return_status=True,
            )

            if status in ("saved", "duplicate"):
                self._publish_ack(record["device_id"], record.get("ack_topic") or f"{record['device_id']}/ack", record["message_id"], status)
        except Exception as e:
            print(f"[DB][ERROR] direct save failed for {record.get('device_id')}: {e}")
        finally:
            if s is not None:
                s.close()

    def _ingest_worker(self):
        while self.is_running:
            try:
                first = self._ingest_queue.get(timeout=0.5)
            except Empty:
                continue

            batch = [first]
            deadline = time.time() + (self.INGEST_FLUSH_MS / 1000.0)

            while len(batch) < self.INGEST_BATCH_SIZE:
                timeout = deadline - time.time()
                if timeout <= 0:
                    break
                try:
                    item = self._ingest_queue.get(timeout=timeout)
                    batch.append(item)
                except Empty:
                    break

            self._process_ingest_batch(batch)

    def _process_ingest_batch(self, batch: list):
        if not batch or not _DB_ENABLED:
            return

        s = None
        try:
            s = get_session()
            result = _db_save_readings_batch(s, batch)

            statuses = result.get("statuses") if isinstance(result, dict) else None
            if isinstance(statuses, dict):
                for record in batch:
                    mid = record["message_id"]
                    status = statuses.get(mid, "failed")
                    if status in ("saved", "duplicate"):
                        self._publish_ack(record["device_id"], record.get("ack_topic") or f"{record['device_id']}/ack", mid, status)
            elif isinstance(result, dict) and result.get("failed", 0) == 0:
                for record in batch:
                    self._publish_ack(record["device_id"], record.get("ack_topic") or f"{record['device_id']}/ack", record["message_id"], "stored")
            else:
                # conservative fallback: per-record write to avoid false ACKs
                for record in batch:
                    self._store_and_ack_single(record)

        except Exception as e:
            print(f"[DB][ERROR] ingest batch failed: {e}")
            for record in batch:
                self._store_and_ack_single(record)
        finally:
            if s is not None:
                s.close()

    def _disconnect(self, addr, client_sock=None):
        with self._lock:
            device_id = self.client_sockets.pop(addr, None)
            if device_id:
                if device_id in self.connections:
                    self.connections[device_id].is_active = False
                if device_id in self.sensor_data:
                    self.sensor_data[device_id].update_status("Disconnected")
                sock = self.device_sockets.get(device_id)
                if sock is client_sock:
                    self.device_sockets.pop(device_id, None)

                for topic, subscribers in self.topic_subscribers.items():
                    subscribers.discard(device_id)
                print(f"[DISCONNECT] {device_id}")

    def _cleanup_loop(self):
        while self.is_running:
            time.sleep(5)
            try:
                now = datetime.now()
                global_cfg = config_manager.get_device_config("__global__")
                timeout = int(global_cfg.get("timeout", Config.DEVICE_TIMEOUT))

                with self._lock:
                    for device_id, conn in self.connections.items():
                        if not conn.is_active:
                            continue
                        elapsed = (now - conn.last_seen_dt).total_seconds()
                        if elapsed > timeout:
                            conn.is_active = False
                            if device_id in self.sensor_data:
                                self.sensor_data[device_id].update_status("Disconnected")
                            print(f"[TIMEOUT] {device_id} (>{timeout}s)")
            except Exception as e:
                print(f"Cleanup error: {e}")

    def get_all_data(self):
        global_cfg = config_manager.get_device_config("__global__")
        timeout = int(global_cfg.get("timeout", Config.DEVICE_TIMEOUT))

        with self._lock:
            sensors = {did: d.to_dict(timeout) for did, d in self.sensor_data.items()}
            conns = {did: c.to_dict() for did, c in self.connections.items()}

        uptime = datetime.now() - self.start_time
        h, m = uptime.seconds // 3600, (uptime.seconds % 3600) // 60

        return {
            "sensors": sensors,
            "connections": conns,
            "system": {
                "total_messages": self.total_messages,
                "total_devices": len(sensors),
                "active_devices": sum(1 for c in conns.values() if c.get("is_active")),
                "uptime": f"{h} hours {m} minutes",
                "server_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "server_ip": Config.get_local_ip(),
                "ingest_queue_size": self._ingest_queue.qsize(),
            },
        }

    def get_device_data(self, device_id):
        with self._lock:
            if device_id not in self.sensor_data:
                return None
            return {
                "sensor": self.sensor_data[device_id].to_dict(),
                "history": list(self.sensor_data[device_id].data_history)[-100:],
                "connection": self.connections[device_id].to_dict() if device_id in self.connections else {},
            }

    def get_history(self, device_id=None, limit=100):
        with self._lock:
            if device_id:
                if device_id in self.sensor_data:
                    return {
                        "device_id": device_id,
                        "history": list(self.sensor_data[device_id].data_history)[-limit:],
                    }
                return {}
            return {did: list(sd.data_history)[-limit:] for did, sd in self.sensor_data.items()}

    def get_all_alerts(self):
        with self._lock:
            alerts = []
            for sd in self.sensor_data.values():
                alerts.extend(list(sd.alerts)[:20])
        alerts.sort(key=lambda a: a.get("time", ""), reverse=True)
        return alerts[:50]

    def set_device_thresholds(self, device_id, **kwargs):
        with self._lock:
            if device_id in self.sensor_data:
                self.sensor_data[device_id].set_thresholds(**kwargs)
                return True
        return False
