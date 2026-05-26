"""Dashboard room status query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork


@dataclass
class RoomStatusSummary:
    empty: int
    rented: int
    maintenance: int


class GetRoomStatusQuery:
    pass


class GetRoomStatusHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetRoomStatusQuery) -> RoomStatusSummary:
        counts = await self.uow.rooms.count_by_status()
        return RoomStatusSummary(
            empty=counts.get(0, 0),
            rented=counts.get(1, 0),
            maintenance=counts.get(2, 0),
        )
