"""Service domain entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Service:
    service_id: int | None
    service_name: str
    unit_price: float
    landlord_account_id: int | None = None
    unit: str | None = None  # kWh, m3, tháng
    description: str | None = None
    created_date: datetime | None = None
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)
