"""Tenant my-notifications query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.notification import Notification


@dataclass
class GetMyNotificationsQuery:
    account_id: int
    page: int = 1
    page_size: int = 20


@dataclass
class GetMyNotificationsResult:
    notifications: list[Notification]
    total: int
    unread_count: int


class GetMyNotificationsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyNotificationsQuery) -> GetMyNotificationsResult:
        notifications, total = await self.uow.notifications.list(
            filters={"receiver_id": query.account_id},
            page=query.page, page_size=query.page_size,
        )
        unread = await self.uow.notifications.find_unread_count(query.account_id)
        return GetMyNotificationsResult(
            notifications=notifications, total=total, unread_count=unread,
        )
