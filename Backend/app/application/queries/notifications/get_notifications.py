"""Notification queries + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.notification import Notification
from app.domain.exceptions import NotFoundError


@dataclass
class GetNotificationsQuery:
    page: int = 1
    page_size: int = 10
    receiver_id: int | None = None
    sender_id: int | None = None
    is_read: bool | None = None


@dataclass
class GetNotificationsResult:
    notifications: list[Notification]
    total: int


class GetNotificationsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetNotificationsQuery) -> GetNotificationsResult:
        notifications, total = await self.uow.notifications.list_by_user(
            receiver_id=query.receiver_id,
            sender_id=query.sender_id,
            is_read=query.is_read,
            page=query.page,
            page_size=query.page_size,
        )
        return GetNotificationsResult(notifications=notifications, total=total)


@dataclass
class GetUnreadCountQuery:
    receiver_id: int


class GetUnreadCountHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetUnreadCountQuery) -> int:
        return await self.uow.notifications.find_unread_count(query.receiver_id)
