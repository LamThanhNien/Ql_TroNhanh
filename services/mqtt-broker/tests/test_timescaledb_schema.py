from pathlib import Path

from database.orm_models import SensorReading


def test_sensor_data_primary_key_includes_time_column():
    table = SensorReading.__table__
    assert "id" not in table.columns
    assert {column.name for column in table.primary_key.columns} == {"time", "message_id"}


def test_timescaledb_bootstrap_migration_exists():
    migration = (
        Path(__file__).resolve().parents[1]
        / "migrations"
        / "versions"
        / "20260413_01_timescaledb_bootstrap.py"
    )

    assert migration.exists()

    content = migration.read_text(encoding="utf-8")
    assert "create_hypertable('sensor_data'" in content
    assert "sensor_hourly" in content
    assert "sensor_daily" in content
