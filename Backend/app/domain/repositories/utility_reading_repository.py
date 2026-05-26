"""UtilityReading repository interface."""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass

from app.domain.entities.utility_reading import UtilityReading
from app.domain.repositories.base import IRepository


@dataclass
class UtilityReadingExportRow:
    reading_id: int
    room_id: int
    room_number: str | None
    year: int
    month: int
    electric_start: float
    electric_end: float
    water_start: float
    water_end: float


class IUtilityReadingRepository(IRepository[UtilityReading]):
    @abstractmethod
    async def find_by_room_month(self, room_id: int, month: int, year: int) -> UtilityReading | None: ...

    @abstractmethod
    async def sum_usage_by_month(self, year: int, month: int) -> tuple[float, float]:
        """Return (total_electric_usage, total_water_usage) for a given month."""
        ...

    @abstractmethod
    async def list_for_year_export(self, year: int) -> list[UtilityReadingExportRow]:
        """Full-table dump for a given year joined with room number. Use only for admin export."""

    @abstractmethod
    async def list_by_room(self, room_id: int) -> list[UtilityReading]:
        """Return all readings for a room, ordered (year desc, month desc)."""
