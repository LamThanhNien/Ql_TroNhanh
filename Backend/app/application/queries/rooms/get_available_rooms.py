"""Get available rooms query + handler."""

from __future__ import annotations

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.room import Room


class GetAvailableRoomsQuery:
    pass


class GetAvailableRoomsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetAvailableRoomsQuery) -> list[Room]:
        return await self.uow.rooms.find_available()
