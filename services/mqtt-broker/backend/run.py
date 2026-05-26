import os
import threading
from datetime import datetime

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from app import create_app
from config.config import Config
from database.db import get_database_url, init_db, _redact_url
from mqtt.mqtt_server import MQTTServer
from services.data_service import DataService
from services.ota_service import OTAService


def main():
    print(f"ESP32 Architecture API Server - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        db_url = get_database_url()
        print(f"[DB][STARTUP] Connecting to: {_redact_url(db_url)}")
        init_result = init_db()
        capability_status = init_result["capabilities"]
        schema_status = init_result["schema"]
        print(f"[DB][STARTUP] Extensions: {', '.join(capability_status.extensions)}")
        print(f"[DB][STARTUP] Hypertables: {', '.join(capability_status.hypertables)}")
        print(f"[DB][STARTUP] Rollups: {', '.join(schema_status.views)}")
    except Exception as exc:
        print(f"[DB][ERROR] Could not initialise database: {type(exc).__name__}: {exc}")
        raise SystemExit(1)

    mqtt_server = MQTTServer()
    data_service = DataService(mqtt_server)

    ip = Config.get_local_ip()
    api_base = os.environ.get("OTA_PUBLIC_BASE") or f"http://{ip}:{Config.WEB_PORT}"
    ota_service = OTAService(mqtt_server=mqtt_server, api_base_url=api_base)
    mqtt_server.set_ota_service(ota_service)
    data_service.ota_service = ota_service

    app = create_app(data_service)

    threading.Thread(target=mqtt_server.start, daemon=True).start()

    print(f"REST API Backend: http://{ip}:{Config.WEB_PORT}")
    print(f"OTA public base:  {api_base}")
    print(f"MQTT Broker:      {ip}:{Config.MQTT_PORT}")
    print("REST API is running (Press CTRL+C to quit)...\n")

    try:
        app.run(host=Config.HOST, port=Config.WEB_PORT, debug=False, use_reloader=False)
    except KeyboardInterrupt:
        mqtt_server.stop()
    except Exception as exc:
        print(f"Critical Error: {exc}")
        mqtt_server.stop()


if __name__ == "__main__":
    main()
