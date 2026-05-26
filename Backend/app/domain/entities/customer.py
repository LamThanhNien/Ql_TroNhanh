"""Customer domain entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Customer:
    customer_id: int | None
    full_name: str
    landlord_account_id: int | None = None
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    address: str | None = None
    permanent_address: str | None = None
    account_id: int | None = None
    created_date: datetime | None = None
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)
