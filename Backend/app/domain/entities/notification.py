"""Notification domain entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Notification:
    notification_id: int | None
    receiver_id: int
    title: str
    content: str
    landlord_account_id: int | None = None
    type: int = 0  # 0=General, 1=Bill, 2=Contract, 3=Request, 4=IoT_Alert
    sender_id: int | None = None
    reference_id: int | None = None
    is_read: bool = False
    created_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)

    TYPE_GENERAL = 0
    TYPE_BILL = 1
    TYPE_CONTRACT = 2
    TYPE_REQUEST = 3
    TYPE_IOT = 4

    def mark_read(self):
        self.is_read = True
