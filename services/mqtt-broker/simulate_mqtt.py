import sys
import os
import time
import json
import uuid
import paho.mqtt.publish as publish

sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from database.db import init_db

print("Initializing database...")
init_db()
print("Database initialized.")

broker = '127.0.0.1'
topic = "esp32_kitchen/sensor/data"

def run_test():
    msg_id = str(uuid.uuid4())
    ts = int(time.time())

    payload = {
        "device_id": "esp32_kitchen",
        "timestamp": ts,
        "message_id": msg_id,
        "electricity_delta": 0.5,
        "water_delta": 2.0
    }

    print(f"Sending MSG 1 -> {payload}")
    publish.single(topic, payload=json.dumps(payload), hostname=broker)
    time.sleep(1)

    print(f"Sending DUPLICATE MSG 1 (should be ignored by DB) -> {payload}")
    publish.single(topic, payload=json.dumps(payload), hostname=broker)
    time.sleep(1)

    payload2 = {
        "device_id": "esp32_kitchen",
        "timestamp": ts + 10,
        "message_id": str(uuid.uuid4()),
        "electricity_delta": 0.3,
        "water_delta": 1.5
    }
    
    print(f"Sending MSG 2 -> {payload2}")
    publish.single(topic, payload=json.dumps(payload2), hostname=broker)
    
    print("Test messages sent.")

if __name__ == '__main__':
    run_test()
