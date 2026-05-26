"""Auto-fill utility readings from IoT cumulative data."""

from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.utility_reading import UtilityReading
from app.infrastructure.iot.mqtt_service_client import MqttServiceClient


@dataclass
class AutoFillResult:
    room_id: int
    room_number: str
    device_id: str
    electric_start: float
    electric_end: float
    water_start: float
    water_end: float
    status: str  # "created" | "updated" | "skipped"


@dataclass
class AutoFillReadingsCommand:
    month: int
    year: int
    device_id: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class AutoFillReadingsHandler:
    def __init__(self, uow: IUnitOfWork, mqtt_client: MqttServiceClient):
        self.uow = uow
        self.mqtt = mqtt_client

    async def handle(self, cmd: AutoFillReadingsCommand) -> list[AutoFillResult]:
        mappings = await self.uow.iot_device_maps.find_all_active()
        mappings = [m for m in mappings if getattr(m, "service_enabled", True)]
        if cmd.device_id:
            mappings = [m for m in mappings if m.device_id == cmd.device_id]

        results: list[AutoFillResult] = []

        for mapping in mappings:
            room = await self.uow.rooms.get(mapping.room_id)
            if not room:
                continue

            # Previous month's end = this month's start
            prev_month, prev_year = cmd.month - 1, cmd.year
            if prev_month < 1:
                prev_month, prev_year = 12, cmd.year - 1

            prev_reading = await self.uow.utility_readings.find_by_room_month(
                mapping.room_id, prev_month, prev_year
            )
            electric_start = prev_reading.electric_end if prev_reading else 0.0
            water_start = prev_reading.water_end if prev_reading else 0.0

            # Sum deltas for this month's range from broker history.
            last_day = monthrange(cmd.year, cmd.month)[1]
            period_start = date(cmd.year, cmd.month, 1).isoformat()
            period_end = f"{date(cmd.year, cmd.month, last_day).isoformat()} 23:59:59"
            try:
                delta = await self.mqtt.get_period_delta(
                    mapping.device_id, period_start, period_end,
                )
            except Exception:
                delta = None
            e_delta = float(delta.get("electricity_delta_sum", 0.0)) if delta else 0.0
            w_delta = float(delta.get("water_delta_sum", 0.0)) if delta else 0.0

            electric_end = electric_start + e_delta
            water_end = water_start + w_delta

            # Check if reading already exists for this month
            existing = await self.uow.utility_readings.find_by_room_month(
                mapping.room_id, cmd.month, cmd.year
            )

            if existing:
                existing.electric_end = electric_end
                existing.water_end = water_end
                existing.electric_start = electric_start
                existing.water_start = water_start
                existing.source = "IOT"
                existing.confirmation_status = "PENDING_CONFIRM"
                existing.confirmed_at = None
                await self.uow.utility_readings.update(existing)
                status = "updated"
            else:
                reading = UtilityReading(
                    id=None,
                    room_id=mapping.room_id,
                    month=cmd.month,
                    year=cmd.year,
                    electric_start=electric_start,
                    electric_end=electric_end,
                    water_start=water_start,
                    water_end=water_end,
                    source="IOT",
                    confirmation_status="PENDING_CONFIRM",
                )
                await self.uow.utility_readings.add(reading)
                status = "created"

            results.append(AutoFillResult(
                room_id=mapping.room_id,
                room_number=room.room_number,
                device_id=mapping.device_id,
                electric_start=electric_start,
                electric_end=electric_end,
                water_start=water_start,
                water_end=water_end,
                status=status,
            ))

        await AuditLogger(self.uow).log(
            action="AUTO_FILL_READINGS",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="utility_reading",
            description=f"Auto-fill chỉ số IoT kỳ {cmd.month:02d}/{cmd.year}: {len(results)} bản ghi",
        )
        await self.uow.commit()
        return results
