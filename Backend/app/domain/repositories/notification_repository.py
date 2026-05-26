"""Notification repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.notification import Notification
from app.domain.repositories.base import IRepository


class INotificationRepository(IRepository[Notification]):
    @abstractmethod
    async def find_unread_count(self, receiver_id: int) -> int: ...

    @abstractmethod
    async def mark_all_read(self, receiver_id: int) -> int:
        """Mark all unread notifications as read. Return count updated."""
        ...

    @abstractmethod
    async def list_by_user(
        self,
        receiver_id: int,
        sender_id: int | None = None,
        is_read: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Notification], int]:
        """List notifications where user is receiver, or optionally also sender."""
        ...
