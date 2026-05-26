from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Index, Numeric, String
from sqlalchemy.orm import DeclarativeBase


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_utc_timestamp(value: datetime | None) -> str:
    if value is None:
        return ""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class Base(DeclarativeBase):
    pass


class SensorReading(Base):
    """One row per MQTT reading. Incoming values are deltas."""

    __tablename__ = "sensor_data"

    time = Column(DateTime(timezone=True), primary_key=True, nullable=False, default=utc_now)
    message_id = Column(String(128), primary_key=True, nullable=False)
    device_id = Column(String(64), nullable=False, index=True)
    electricity_delta = Column(Numeric(18, 10), nullable=False, default=0.0)
    water_delta = Column(Numeric(18, 6), nullable=False, default=0.0)
    electricity_total = Column(Numeric(18, 10), nullable=True)
    water_total = Column(Numeric(18, 6), nullable=True)

    __table_args__ = (
        Index("ix_sensor_data_device_time", "device_id", "time"),
        Index("ix_sensor_data_time", "time"),
    )

    def to_dict(self):
        elec_total = float(self.electricity_total) if self.electricity_total is not None else None
        water_total = float(self.water_total) if self.water_total is not None else None
        return {
            "device_id": self.device_id,
            "message_id": self.message_id,
            "timestamp": format_utc_timestamp(self.time),
            "electricity_delta": float(self.electricity_delta),
            "water_delta": float(self.water_delta),
            "electricity_total": elec_total,
            "water_total": water_total,
            "cumulative_electricity": elec_total,
            "cumulative_water": water_total,
            "electricity": float(self.electricity_delta),
            "water": float(self.water_delta),
            "delta_electricity": float(self.electricity_delta),
            "delta_water": float(self.water_delta),
        }


class DeviceCumulative(Base):
    """One row per device storing latest cumulative totals."""

    __tablename__ = "device_cumulative"

    device_id = Column(String(64), primary_key=True)
    cumulative_electricity = Column(Numeric(18, 10), nullable=False, default=0.0)
    cumulative_water = Column(Numeric(18, 6), nullable=False, default=0.0)
    last_electricity = Column(Numeric(18, 10), nullable=False, default=0.0)
    last_water = Column(Numeric(18, 6), nullable=False, default=0.0)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    def to_dict(self):
        return {
            "device_id": self.device_id,
            "cumulative_electricity": float(self.cumulative_electricity),
            "cumulative_water": float(self.cumulative_water),
            "last_electricity": float(self.last_electricity),
            "last_water": float(self.last_water),
            "updated_at": format_utc_timestamp(self.updated_at),
        }
