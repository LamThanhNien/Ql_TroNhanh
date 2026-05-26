from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from app.domain.entities.activity_log import ActivityLog


class IActivityLogRepository(ABC):
    @abstractmethod
    async def add(self, log: ActivityLog) -> ActivityLog: ...

    @abstractmethod
    async def list(
        self,
        *,
        account_id: int | None = None,
        action: str | None = None,
        target_type: str | None = None,
        username_search: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        landlord_account_id: int | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[ActivityLog], int]: ...
