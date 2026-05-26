"""Utility reading CRUD commands + handlers."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.utility_reading import UtilityReading
from app.domain.exceptions import ConflictError, NotFoundError


@dataclass
class CreateReadingCommand:
    room_id: int
    month: int
    year: int
    electric_start: float = 0
    electric_end: float = 0
    water_start: float = 0
    water_end: float = 0
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreateReadingHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateReadingCommand) -> UtilityReading:
        existing = await self.uow.utility_readings.find_by_room_month(
            cmd.room_id, cmd.month, cmd.year,
        )
        if existing:
            raise ConflictError(
                f"Phòng #{cmd.room_id} đã có chỉ số kỳ {cmd.month:02d}/{cmd.year}"
            )
        reading = UtilityReading(
            id=None, room_id=cmd.room_id, month=cmd.month, year=cmd.year,
            electric_start=cmd.electric_start, electric_end=cmd.electric_end,
            water_start=cmd.water_start, water_end=cmd.water_end,
        )
        saved = await self.uow.utility_readings.add(reading)
        await AuditLogger(self.uow).log(
            action="CREATE_UTILITY_READING",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="utility_reading", target_id=saved.id,
            description=f"Tạo chỉ số phòng #{cmd.room_id} kỳ {cmd.month:02d}/{cmd.year}",
        )
        await self.uow.commit()
        return saved


@dataclass
class UpdateReadingCommand:
    """Cập nhật chỉ số. Chế độ MANUAL có thể sửa cả start lẫn end;
    chế độ IOT chỉ nên gửi start. Field nào None thì giữ nguyên."""

    id: int
    electric_start: float | None = None
    water_start: float | None = None
    electric_end: float | None = None
    water_end: float | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateReadingHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateReadingCommand) -> UtilityReading:
        reading = await self.uow.utility_readings.get(cmd.id)
        if not reading:
            raise NotFoundError("UtilityReading", cmd.id)
        changes = []
        if cmd.electric_start is not None and cmd.electric_start != reading.electric_start:
            changes.append(f"điện đầu {reading.electric_start}→{cmd.electric_start}")
            reading.electric_start = cmd.electric_start
        if cmd.water_start is not None and cmd.water_start != reading.water_start:
            changes.append(f"nước đầu {reading.water_start}→{cmd.water_start}")
            reading.water_start = cmd.water_start
        if cmd.electric_end is not None and cmd.electric_end != reading.electric_end:
            changes.append(f"điện cuối {reading.electric_end}→{cmd.electric_end}")
            reading.electric_end = cmd.electric_end
        if cmd.water_end is not None and cmd.water_end != reading.water_end:
            changes.append(f"nước cuối {reading.water_end}→{cmd.water_end}")
            reading.water_end = cmd.water_end
        saved = await self.uow.utility_readings.update(reading)
        change_desc = ", ".join(changes) if changes else "không đổi"
        await AuditLogger(self.uow).log(
            action="UPDATE_UTILITY_READING",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="utility_reading", target_id=saved.id,
            description=f"Đồng bộ chỉ số đầu #{saved.id} (phòng #{saved.room_id} kỳ {saved.month:02d}/{saved.year}): {change_desc}",
        )
        await self.uow.commit()
        return saved


@dataclass
class DeleteReadingCommand:
    id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class DeleteReadingHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: DeleteReadingCommand):
        reading = await self.uow.utility_readings.get(cmd.id)
        if not reading:
            raise NotFoundError("UtilityReading", cmd.id)
        await self.uow.utility_readings.delete(cmd.id)
        await AuditLogger(self.uow).log(
            action="DELETE_UTILITY_READING",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="utility_reading", target_id=cmd.id,
            description=f"Xóa chỉ số #{cmd.id}",
        )
        await self.uow.commit()


@dataclass
class BulkCreateReadingsCommand:
    records: list[CreateReadingCommand] = field(default_factory=list)
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class BulkCreateReadingsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: BulkCreateReadingsCommand) -> list[UtilityReading]:
        duplicates: list[str] = []
        for record in cmd.records:
            existing = await self.uow.utility_readings.find_by_room_month(
                record.room_id, record.month, record.year,
            )
            if existing:
                duplicates.append(
                    f"phòng #{record.room_id} kỳ {record.month:02d}/{record.year}"
                )
        if duplicates:
            raise ConflictError(
                "Đã có chỉ số cho: " + ", ".join(duplicates)
            )
        results = []
        for record in cmd.records:
            reading = UtilityReading(
                id=None, room_id=record.room_id, month=record.month, year=record.year,
                electric_start=record.electric_start, electric_end=record.electric_end,
                water_start=record.water_start, water_end=record.water_end,
            )
            saved = await self.uow.utility_readings.add(reading)
            results.append(saved)
        await AuditLogger(self.uow).log(
            action="BULK_CREATE_UTILITY_READINGS",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="utility_reading",
            description=f"Nhập chỉ số hàng loạt: {len(results)} bản ghi",
        )
        await self.uow.commit()
        return results
