"""Bootstrap TimescaleDB schema for IoT telemetry."""

from alembic import op
import sqlalchemy as sa


revision = "20260413_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")

    op.create_table(
        "sensor_data",
        sa.Column("time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("message_id", sa.String(length=128), nullable=False),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("electricity_delta", sa.Numeric(18, 10), nullable=False, server_default="0"),
        sa.Column("water_delta", sa.Numeric(18, 6), nullable=False, server_default="0"),
        sa.Column("electricity_total", sa.Numeric(18, 10), nullable=True),
        sa.Column("water_total", sa.Numeric(18, 6), nullable=True),
        sa.PrimaryKeyConstraint("time", "message_id", name="pk_sensor_data"),
    )
    op.execute("SELECT create_hypertable('sensor_data', 'time', if_not_exists => TRUE)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_sensor_data_device_time_desc "
        "ON sensor_data (device_id, time DESC)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_sensor_data_time_desc "
        "ON sensor_data (time DESC)"
    )

    op.create_table(
        "device_cumulative",
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("cumulative_electricity", sa.Numeric(18, 10), nullable=False, server_default="0"),
        sa.Column("cumulative_water", sa.Numeric(18, 6), nullable=False, server_default="0"),
        sa.Column("last_electricity", sa.Numeric(18, 10), nullable=False, server_default="0"),
        sa.Column("last_water", sa.Numeric(18, 6), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.PrimaryKeyConstraint("device_id", name="pk_device_cumulative"),
    )
    op.create_index(
        "ix_device_cumulative_updated_at",
        "device_cumulative",
        ["updated_at"],
        unique=False,
    )

    op.execute(
        """
        CREATE MATERIALIZED VIEW sensor_hourly
        WITH (timescaledb.continuous) AS
        SELECT
          time_bucket(INTERVAL '1 hour', time) AS bucket,
          device_id,
          SUM(electricity_delta) AS total_electricity,
          SUM(water_delta) AS total_water,
          COUNT(*) AS readings
        FROM sensor_data
        GROUP BY bucket, device_id
        WITH NO DATA
        """
    )
    op.execute(
        """
        CREATE MATERIALIZED VIEW sensor_daily
        WITH (timescaledb.continuous) AS
        SELECT
          time_bucket(INTERVAL '1 day', time) AS bucket,
          device_id,
          SUM(electricity_delta) AS total_electricity,
          SUM(water_delta) AS total_water,
          COUNT(*) AS readings
        FROM sensor_data
        GROUP BY bucket, device_id
        WITH NO DATA
        """
    )


def downgrade() -> None:
    op.execute("DROP MATERIALIZED VIEW IF EXISTS sensor_daily")
    op.execute("DROP MATERIALIZED VIEW IF EXISTS sensor_hourly")
    op.drop_index("ix_device_cumulative_updated_at", table_name="device_cumulative")
    op.drop_table("device_cumulative")
    op.execute("DROP TABLE IF EXISTS sensor_data")
