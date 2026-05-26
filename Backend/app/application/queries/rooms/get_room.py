"""Get single room query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.room import Room
from app.domain.exceptions import NotFoundError


@dataclass
class GetRoomQuery:
    room_id: int


class GetRoomHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetRoomQuery) -> Room:
        room = await self.uow.rooms.get(query.room_id)
        if not room:
            raise NotFoundError("Room", query.room_id)
        return room
