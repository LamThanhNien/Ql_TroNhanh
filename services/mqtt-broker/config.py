import os
import socket


class Config:
    MDNS_NAME = "esp32-sensor-server"
    HOST = "0.0.0.0"
    MQTT_PORT = 1883
    WEB_PORT = 5000

    TOPIC_FORMATS = {
        "electricity": "{device_id}/sensor/electricity",
        "water": "{device_id}/sensor/water",
        "status": "{device_id}/sensor/status",
    }

    MAX_DEVICES = 20
    DEVICE_TIMEOUT = 60

    REQUIRE_MQTT_AUTH = os.getenv("REQUIRE_MQTT_AUTH", "false").lower() == "true"

    @staticmethod
    def get_local_ip():
        """Return the machine's LAN IP address."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 1))
            ip = s.getsockname()[0]
            s.close()

            if ip.startswith("127.") or ip == "0.0.0.0":
                for candidate in socket.gethostbyname_ex(socket.gethostname())[2]:
                    if not candidate.startswith("127."):
                        return candidate

            return ip
        except Exception:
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