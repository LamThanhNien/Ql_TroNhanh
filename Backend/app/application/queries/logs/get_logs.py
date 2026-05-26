from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.activity_log import ActivityLog


@dataclass
class GetLogsQuery:
    account_id: int | None = None
    action: str | None = None
    target_type: str | None = None
    username_search: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    page: int = 1
    page_size: int = 20


class GetLogsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, q: GetLogsQuery) -> tuple[list[ActivityLog], int]:
        return await self.uow.activity_logs.list(
            account_id=q.account_id,
            action=q.action,
            target_type=q.target_type,
            username_search=q.username_search,
            date_from=q.date_from,
            date_to=q.date_to,
            page=q.page,
            page_size=q.page_size,
        )
