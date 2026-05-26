from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import text


BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from database.db import (
    REQUIRED_TABLES,
    REQUIRED_VIEWS,
    get_database_url,
    inspect_database_capabilities,
    inspect_schema_state,
    _get_engine,
    _redact_url,
)


def main() -> int:
    engine = _get_engine()
    capability_status = inspect_database_capabilities(engine)
    schema_status = inspect_schema_state(engine)

    print(f"[verify] DATABASE_URL: {_redact_url(get_database_url())}")
    print(f"[verify] Extensions: {', '.join(capability_status.extensions)}")
    print(f"[verify] Hypertables: {', '.join(capability_status.hypertables)}")
    print(f"[verify] Tables: {', '.join(schema_status.tables)}")
    print(f"[verify] Views: {', '.join(schema_status.views)}")

    with engine.connect() as conn:
        index_names = tuple(
            conn.execute(
                text(
                    "SELECT indexname FROM pg_indexes "
                    "WHERE schemaname = 'public' AND tablename = 'sensor_data' "
                    "ORDER BY indexname"
                )
            ).scalars().all()
        )
    print(f"[verify] Indexes: {', '.join(index_names)}")

    missing_indexes = [
        name
        for name in ("ix_sensor_data_device_time_desc", "ix_sensor_data_time_desc")
        if name not in index_names
    ]

    if not capability_status.ok:
        print(f"[verify][FAIL] {capability_status.reason}")
        return 1
    if not schema_status.ok:
        print(f"[verify][FAIL] {schema_status.reason}")
        return 1
    if missing_indexes:
        print(f"[verify][FAIL] Missing indexes: {', '.join(missing_indexes)}")
        return 1
    if any(name not in schema_status.tables for name in REQUIRED_TABLES):
        print("[verify][FAIL] Missing required tables")
        return 1
    if any(name not in schema_status.views for name in REQUIRED_VIEWS):
        print("[verify][FAIL] Missing required rollups")
        return 1

    print("[verify][OK] TimescaleDB schema is ready")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
