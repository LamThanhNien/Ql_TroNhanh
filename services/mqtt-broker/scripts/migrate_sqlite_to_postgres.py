import argparse
import os
import sqlite3
import sys
from datetime import datetime

from sqlalchemy import create_engine, text


def _normalize_pg_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg2://", 1)
    if url.startswith("postgresql://") and "postgresql+psycopg2://" not in url:
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


def _connect_sqlite(path: str) -> sqlite3.Connection:
    if not os.path.exists(path):
        raise FileNotFoundError(f"SQLite DB not found at {path}")
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _normalize_timestamp(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value)
    return value


def _table_exists_sqlite(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def _count_sqlite(conn: sqlite3.Connection, table: str) -> int:
    row = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
    return int(row[0]) if row else 0


def _count_postgres(engine, table: str) -> int:
    with engine.connect() as conn:
        row = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).fetchone()
        return int(row[0]) if row else 0


def _copy_sensor_data(sqlite_conn, pg_conn, batch_size: int) -> int:
    src = sqlite_conn.cursor()
    src.execute(
        """
        SELECT id, device_id, message_id, electricity_delta, water_delta, timestamp
        FROM sensor_data
        ORDER BY id
        """
    )
    dst = pg_conn.cursor()
    insert_sql = """
        INSERT INTO sensor_data (
            id, device_id, message_id, electricity_delta, water_delta, timestamp
        ) VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING
    """

    total = 0
    while True:
        rows = src.fetchmany(batch_size)
        if not rows:
            break
        payload = []
        for r in rows:
            payload.append(
                (
                    r["id"],
                    r["device_id"],
                    r["message_id"],
                    float(r["electricity_delta"]) if r["electricity_delta"] is not None else 0.0,
                    float(r["water_delta"]) if r["water_delta"] is not None else 0.0,
                    _normalize_timestamp(r["timestamp"]),
                )
            )
        dst.executemany(insert_sql, payload)
        pg_conn.commit()
        total += len(payload)
        print(f"[COPY] sensor_data: {total} rows migrated")
    return total


def _copy_device_cumulative(sqlite_conn, pg_conn, batch_size: int) -> int:
    src = sqlite_conn.cursor()
    src.execute(
        """
        SELECT device_id, cumulative_electricity, cumulative_water, last_electricity, last_water, updated_at
        FROM device_cumulative
        ORDER BY device_id
        """
    )
    dst = pg_conn.cursor()
    insert_sql = """
        INSERT INTO device_cumulative (
            device_id,
            cumulative_electricity,
            cumulative_water,
            last_electricity,
            last_water,
            updated_at
        ) VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (device_id) DO UPDATE SET
            cumulative_electricity = EXCLUDED.cumulative_electricity,
            cumulative_water = EXCLUDED.cumulative_water,
            last_electricity = EXCLUDED.last_electricity,
            last_water = EXCLUDED.last_water,
            updated_at = EXCLUDED.updated_at
    """

    total = 0
    while True:
        rows = src.fetchmany(batch_size)
        if not rows:
            break
        payload = []
        for r in rows:
            payload.append(
                (
                    r["device_id"],
                    float(r["cumulative_electricity"]) if r["cumulative_electricity"] is not None else 0.0,
                    float(r["cumulative_water"]) if r["cumulative_water"] is not None else 0.0,
                    float(r["last_electricity"]) if r["last_electricity"] is not None else 0.0,
                    float(r["last_water"]) if r["last_water"] is not None else 0.0,
                    _normalize_timestamp(r["updated_at"]),
                )
            )
        dst.executemany(insert_sql, payload)
        pg_conn.commit()
        total += len(payload)
        print(f"[COPY] device_cumulative: {total} rows migrated")
    return total


def _set_sensor_sequence(pg_conn):
    cur = pg_conn.cursor()
    cur.execute(
        """
        SELECT setval(
            pg_get_serial_sequence('sensor_data', 'id'),
            COALESCE((SELECT MAX(id) FROM sensor_data), 1),
            true
        )
        """
    )
    pg_conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Migrate SQLite data to PostgreSQL with batch inserts.")
    parser.add_argument(
        "--sqlite",
        default=os.path.join("backend", "data", "sensor_data.db"),
        help="Path to SQLite DB file (default: backend/data/sensor_data.db)",
    )
    parser.add_argument(
        "--postgres",
        default=os.getenv("DATABASE_URL", ""),
        help="PostgreSQL URL (default: DATABASE_URL)",
    )
    parser.add_argument("--batch-size", type=int, default=5000, help="Rows per batch (default: 5000)")
    args = parser.parse_args()

    if not args.postgres:
        raise SystemExit("Missing PostgreSQL URL. Set DATABASE_URL or pass --postgres.")

    sqlite_path = os.path.abspath(args.sqlite)
    pg_url = _normalize_pg_url(args.postgres)

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    backend_path = os.path.join(repo_root, "backend")
    if backend_path not in sys.path:
        sys.path.insert(0, backend_path)

    from database.orm_models import Base  # noqa: E402

    print(f"[INFO] SQLite source: {sqlite_path}")
    print(f"[INFO] PostgreSQL target: {pg_url}")

    sqlite_conn = _connect_sqlite(sqlite_path)
    engine = create_engine(pg_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)

    pg_conn = engine.raw_connection()
    try:
        if _table_exists_sqlite(sqlite_conn, "sensor_data"):
            print(f"[INFO] sensor_data rows in SQLite: {_count_sqlite(sqlite_conn, 'sensor_data')}")
            _copy_sensor_data(sqlite_conn, pg_conn, args.batch_size)
            _set_sensor_sequence(pg_conn)
            print(f"[INFO] sensor_data rows in PostgreSQL: {_count_postgres(engine, 'sensor_data')}")
        else:
            print("[WARN] sensor_data table not found in SQLite. Skipping.")

        if _table_exists_sqlite(sqlite_conn, "device_cumulative"):
            print(f"[INFO] device_cumulative rows in SQLite: {_count_sqlite(sqlite_conn, 'device_cumulative')}")
            _copy_device_cumulative(sqlite_conn, pg_conn, args.batch_size)
            print(f"[INFO] device_cumulative rows in PostgreSQL: {_count_postgres(engine, 'device_cumulative')}")
        else:
            print("[WARN] device_cumulative table not found in SQLite. Skipping.")
    finally:
        try:
            pg_conn.close()
        except Exception:
            pass
        sqlite_conn.close()


if __name__ == "__main__":
    main()
