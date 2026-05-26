"""MaintenanceRequest domain entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.exceptions import DomainError


@dataclass
class MaintenanceRequest:
    request_id: int | None
    customer_id: int
    room_id: int
    content: str
    landlord_account_id: int | None = None
    status: int = 0  # 0=Pending, 1=Processing, 2=Completed
    response: str | None = None
    created_date: datetime | None = None
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)

    STATUS_PENDING = 0
    STATUS_PROCESSING = 1
    STATUS_COMPLETED = 2

    def start_processing(self):
        if self.status != self.STATUS_PENDING:
            raise DomainError("Can only start processing pending requests")
        self.status = self.STATUS_PROCESSING

    def complete(self, response_text: str | None = None):
        if self.status == self.STATUS_COMPLETED:
            raise DomainError("Request already completed")
        self.status = self.STATUS_COMPLETED
        if response_text:
            self.response = response_text

    def update_status(self, new_status: int, response_text: str | None = None):
        if new_status not in (self.STATUS_PENDING, self.STATUS_PROCESSING, self.STATUS_COMPLETED):
            raise DomainError(f"Invalid status: {new_status}")
        self.status = new_status
        if response_text is not None:
            self.response = response_text
