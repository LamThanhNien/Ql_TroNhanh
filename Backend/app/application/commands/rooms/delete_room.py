"""Delete room command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError, ConflictError


@dataclass
class DeleteRoomCommand:
    room_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class DeleteRoomHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: DeleteRoomCommand):
        room = await self.uow.rooms.get(cmd.room_id)
        if not room:
            raise NotFoundError("Room", cmd.room_id)

        if room.status == room.STATUS_RENTED:
            raise ConflictError("Không thể xóa phòng đang được thuê")

        await self.uow.rooms.delete(cmd.room_id)
        await AuditLogger(self.uow).log(
            action="DELETE_ROOM",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="room", target_id=cmd.room_id,
            description=f"Xóa phòng {room.room_number}",
        )
        await self.uow.commit()
