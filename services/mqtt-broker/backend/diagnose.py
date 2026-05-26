"""
TimescaleDB diagnostic entrypoint for the IoT service.

Run:
    cd backend
    python diagnose.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import text

from database.db import (
    get_database_url,
    get_session,
    init_db,
    inspect_database_capabilities,
    inspect_schema_state,
    _get_engine,
    _redact_url,
)


ROOT = Path(__file__).resolve().parents[1]
VERIFY_SCRIPT = ROOT / "scripts" / "verify_timescaledb.py"


def main() -> int:
    print("== IoT TimescaleDB Diagnose ==")
    print(f"Active DB URL: {_redact_url(get_database_url())}")

    init_result = init_db()
    capability_status = init_result["capabilities"]
    schema_status = init_result["schema"]

    print(f"Extensions: {', '.join(capability_status.extensions)}")
    print(f"Hypertables: {', '.join(capability_status.hypertables)}")
    print(f"Tables: {', '.join(schema_status.tables)}")
    print(f"Views: {', '.join(schema_status.views)}")

    engine = _get_engine()
    with engine.connect() as conn:
        jobs = conn.execute(
            text(
                "SELECT COUNT(*) FROM timescaledb_information.jobs "
                "WHERE hypertable_name = 'sensor_data' OR hypertable_name IS NULL"
            )
        ).scalar_one()
        sensor_rows = conn.execute(text("SELECT COUNT(*) FROM sensor_data")).scalar_one()
        cumulative_rows = conn.execute(text("SELECT COUNT(*) FROM device_cumulative")).scalar_one()

    print(f"Timescale jobs: {jobs}")
    print(f"sensor_data rows: {sensor_rows}")
    print(f"device_cumulative rows: {cumulative_rows}")
    print(f"Verifier script: {VERIFY_SCRIPT}")

    if not capability_status.ok or not schema_status.ok:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
