"""Room domain entity with status transition rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.exceptions import DomainError


@dataclass
class Room:
    room_id: int | None
    room_number: str
    price: float
    landlord_account_id: int | None = None
    status: int = 0  # 0=Empty, 1=Rented, 2=Maintenance
    area: float | None = None
    address: str | None = None
    description: str | None = None
    import_source: str | None = None
    created_date: datetime | None = None
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)

    STATUS_EMPTY = 0
    STATUS_RENTED = 1
    STATUS_MAINTENANCE = 2

    _VALID_TRANSITIONS = {
        STATUS_EMPTY: {STATUS_RENTED, STATUS_MAINTENANCE},
        STATUS_RENTED: {STATUS_EMPTY, STATUS_MAINTENANCE},
        STATUS_MAINTENANCE: {STATUS_EMPTY},
    }

    _VALID_IMPORT_SOURCES = {"WIZARD", "CSV"}

    def is_available(self) -> bool:
        return self.status == self.STATUS_EMPTY

    def mark_rented(self):
        self._transition_to(self.STATUS_RENTED)

    def mark_empty(self):
        self._transition_to(self.STATUS_EMPTY)

    def mark_maintenance(self):
        self._transition_to(self.STATUS_MAINTENANCE)

    def _transition_to(self, new_status: int):
        allowed = self._VALID_TRANSITIONS.get(self.status, set())
        if new_status not in allowed:
            raise DomainError(
                f"Cannot transition room from status {self.status} to {new_status}"
            )
        self.status = new_status

    @classmethod
    def import_rented(
        cls,
        *,
        room_number: str,
        price: float,
        area: float | None,
        description: str | None,
        import_source: str,
    ) -> "Room":
        if import_source not in cls._VALID_IMPORT_SOURCES:
            raise DomainError(f"import_source must be one of {cls._VALID_IMPORT_SOURCES}")
        return cls(
            room_id=None,
            room_number=room_number,
            price=price,
            area=area,
            description=description,
            status=cls.STATUS_RENTED,
            import_source=import_source,
        )
