"""IotDeviceMap domain entity — links an IoT device_id to a room."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class IotDeviceMap:
    id: int | None
    device_id: str
    room_id: int
    landlord_account_id: int | None = None
    label: str | None = None
    is_active: bool = True
    service_enabled: bool = True
    created_date: datetime | None = None
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)
