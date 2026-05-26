"""Create room command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.room import Room
from app.domain.exceptions import ConflictError


@dataclass
class CreateRoomCommand:
    room_number: str
    price: float
    area: float | None = None
    description: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreateRoomHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateRoomCommand) -> Room:
        existing = await self.uow.rooms.find_by_number(cmd.room_number)
        if existing:
            raise ConflictError(f"Phòng {cmd.room_number} đã tồn tại")

        room = Room(
            room_id=None,
            room_number=cmd.room_number,
            price=cmd.price,
            area=cmd.area,
            description=cmd.description,
        )
        saved = await self.uow.rooms.add(room)
        await AuditLogger(self.uow).log(
            action="CREATE_ROOM",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="room", target_id=saved.room_id,
            description=f"Tạo phòng {saved.room_number}: giá {saved.price:,.0f}đ",
        )
        await self.uow.commit()
        return saved
