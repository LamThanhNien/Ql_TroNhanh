"""List rooms query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.room import Room


@dataclass
class GetRoomsQuery:
    page: int = 1
    page_size: int = 10
    status: int | None = None
    search: str | None = None
    min_price: float | None = None
    max_price: float | None = None


@dataclass
class GetRoomsResult:
    rooms: list[Room]
    total: int


class GetRoomsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetRoomsQuery) -> GetRoomsResult:
        filters: dict = {}
        if query.status is not None:
            filters["status"] = query.status
        if query.search:
            filters["search"] = query.search
        if query.min_price is not None:
            filters["min_price"] = query.min_price
        if query.max_price is not None:
            filters["max_price"] = query.max_price
        rooms, total = await self.uow.rooms.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetRoomsResult(rooms=rooms, total=total)
