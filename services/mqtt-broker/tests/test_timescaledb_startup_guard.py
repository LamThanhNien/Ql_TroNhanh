import pytest

from database.db import check_database_capabilities, build_database_url


def test_runtime_requires_database_url_and_never_falls_back_to_sqlite():
    with pytest.raises(RuntimeError, match="DATABASE_URL is required"):
        build_database_url("")


def test_startup_fails_when_timescaledb_extension_missing():
    status = check_database_capabilities(
        dialect="postgresql",
        extensions=["plpgsql"],
        hypertables=[],
    )
    assert status.ok is False
    assert "timescaledb" in status.reason


def test_startup_accepts_timescaledb_extension_and_sensor_hypertable():
    status = check_database_capabilities(
        dialect="postgresql",
        extensions=["plpgsql", "timescaledb"],
        hypertables=["sensor_data"],
    )
    assert status.ok is True
    assert status.reason == "ok"
