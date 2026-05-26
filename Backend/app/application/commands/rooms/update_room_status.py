"""Update room status command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.room import Room
from app.domain.exceptions import NotFoundError


@dataclass
class UpdateRoomStatusCommand:
    room_id: int
    status: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateRoomStatusHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateRoomStatusCommand) -> Room:
        room = await self.uow.rooms.get(cmd.room_id)
        if not room:
            raise NotFoundError("Room", cmd.room_id)

        # Domain entity validates the transition
        room._transition_to(cmd.status)
        saved = await self.uow.rooms.update(room)
        await AuditLogger(self.uow).log(
            action="UPDATE_ROOM_STATUS",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="room", target_id=saved.room_id,
            description=f"Cập nhật trạng thái phòng {saved.room_number} → {cmd.status}",
        )
        await self.uow.commit()
        return saved
