"""OnboardingSession domain entity — wizard state machine for legacy landlord import."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.exceptions import DomainError


@dataclass
class OnboardingSession:
    id: int | None
    landlord_account_id: int
    current_step: int = 1
    payload: dict = field(default_factory=dict)
    status: str = "IN_PROGRESS"
    created_at: datetime | None = None
    updated_at: datetime | None = None

    STATUS_IN_PROGRESS = "IN_PROGRESS"
    STATUS_COMMITTED = "COMMITTED"
    STATUS_CANCELLED = "CANCELLED"

    FINAL_STEP = 5

    @classmethod
    def start(cls, *, landlord_account_id: int) -> "OnboardingSession":
        return cls(
            id=None,
            landlord_account_id=landlord_account_id,
            current_step=1,
            payload={},
            status=cls.STATUS_IN_PROGRESS,
        )

    def advance_to(self, next_step: int, *, payload_patch: dict) -> None:
        if self.status != self.STATUS_IN_PROGRESS:
            raise DomainError("Session already committed or cancelled")
        if next_step != self.current_step + 1 and next_step != self.current_step:
            raise DomainError(
                f"Steps must be sequential; current={self.current_step}, requested={next_step}"
            )
        if next_step > self.FINAL_STEP:
            raise DomainError(f"Max step is {self.FINAL_STEP}")
        self.payload = {**self.payload, **payload_patch}
        self.current_step = next_step

    def commit(self) -> None:
        if self.status != self.STATUS_IN_PROGRESS:
            raise DomainError("Session already committed or cancelled")
        if self.current_step != self.FINAL_STEP:
            raise DomainError(f"Can only commit from step 5 (current={self.current_step})")
        self.status = self.STATUS_COMMITTED

    def cancel(self) -> None:
        if self.status != self.STATUS_IN_PROGRESS:
            raise DomainError("Session already committed or cancelled")
        self.status = self.STATUS_CANCELLED
