"""Utility reading queries + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.utility_reading import UtilityReading
from app.domain.exceptions import NotFoundError


@dataclass
class GetReadingsQuery:
    page: int = 1
    page_size: int = 10
    room_id: int | None = None
    month: int | None = None
    year: int | None = None


@dataclass
class GetReadingsResult:
    readings: list[UtilityReading]
    total: int


class GetReadingsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetReadingsQuery) -> GetReadingsResult:
        filters: dict = {}
        if query.room_id is not None:
            filters["room_id"] = query.room_id
        if query.month is not None:
            filters["month"] = query.month
        if query.year is not None:
            filters["year"] = query.year
        readings, total = await self.uow.utility_readings.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetReadingsResult(readings=readings, total=total)


@dataclass
class GetReadingQuery:
    reading_id: int


class GetReadingHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetReadingQuery) -> UtilityReading:
        reading = await self.uow.utility_readings.get(query.reading_id)
        if not reading:
            raise NotFoundError("UtilityReading", query.reading_id)
        return reading


@dataclass
class GetReadingByRoomMonthQuery:
    room_id: int
    month: int
    year: int


class GetReadingByRoomMonthHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetReadingByRoomMonthQuery) -> UtilityReading | None:
        return await self.uow.utility_readings.find_by_room_month(
            query.room_id, query.month, query.year,
        )
