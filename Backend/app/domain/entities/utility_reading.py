"""UtilityReading domain entity (replaces SoDienNuoc)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.value_objects.utility_usage import UtilityUsage


@dataclass
class UtilityReading:
    id: int | None
    room_id: int
    month: int
    year: int
    landlord_account_id: int | None = None
    electric_start: float = 0.0
    electric_end: float = 0.0
    water_start: float = 0.0
    water_end: float = 0.0
    source: str = "MANUAL"
    confirmation_status: str = "CONFIRMED"
    confirmed_at: datetime | None = None
    created_date: datetime | None = None
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)

    @property
    def electric_usage(self) -> float:
        return max(0.0, self.electric_end - self.electric_start)

    @property
    def water_usage(self) -> float:
        return max(0.0, self.water_end - self.water_start)

    @property
    def electric(self) -> UtilityUsage:
        return UtilityUsage(self.electric_start, self.electric_end)

    @property
    def water(self) -> UtilityUsage:
        return UtilityUsage(self.water_start, self.water_end)
