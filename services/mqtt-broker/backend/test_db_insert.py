"""
Minimal insert/read smoke test for the Timescale-backed IoT service.

Run:
    cd backend
    python test_db_insert.py
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from database.db import get_database_url, get_session, init_db, _redact_url
from repository.sensor_repository import get_cumulative_by_device, get_history, save_reading


def main() -> int:
    print("== IoT DB Insert Smoke Test ==")
    print(f"DB URL: {_redact_url(get_database_url())}")

    init_db()

    test_device = "test_device_001"
    test_message_id = f"smoke:{int(datetime.now(timezone.utc).timestamp())}"
    test_timestamp = datetime.now(timezone.utc)

    with get_session() as session:
        result = save_reading(
            session=session,
            device_id=test_device,
            electricity_delta=Decimal("0.00012345"),
            water_delta=Decimal("0.00005678"),
            message_id=test_message_id,
            timestamp=test_timestamp,
            electricity_total=Decimal("10.00012345"),
            water_total=Decimal("20.000056"),
        )
        print(f"Insert result: {result}")

    with get_session() as session:
        history = get_history(session, device_id=test_device, limit=3)
        cumulative = get_cumulative_by_device(session, test_device)

    print(f"History rows: {len(history)}")
    if history:
        print(f"Latest record: {history[0]}")
    print(f"Cumulative: {cumulative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
