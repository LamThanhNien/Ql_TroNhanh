"""Update room command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.room import Room
from app.domain.exceptions import NotFoundError


@dataclass
class UpdateRoomCommand:
    room_id: int
    room_number: str | None = None
    price: float | None = None
    area: float | None = None
    description: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateRoomHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateRoomCommand) -> Room:
        room = await self.uow.rooms.get(cmd.room_id)
        if not room:
            raise NotFoundError("Room", cmd.room_id)

        if cmd.room_number is not None:
            room.room_number = cmd.room_number
        if cmd.price is not None:
            room.price = cmd.price
        if cmd.area is not None:
            room.area = cmd.area
        if cmd.description is not None:
            room.description = cmd.description

        saved = await self.uow.rooms.update(room)
        await AuditLogger(self.uow).log(
            action="UPDATE_ROOM",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="room", target_id=saved.room_id,
            description=f"Cập nhật phòng {saved.room_number}",
        )
        await self.uow.commit()
        return saved
