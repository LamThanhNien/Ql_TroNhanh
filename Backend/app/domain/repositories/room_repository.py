"""Room repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.room import Room
from app.domain.repositories.base import IRepository


class IRoomRepository(IRepository[Room]):
    @abstractmethod
    async def find_available(self) -> list[Room]: ...

    @abstractmethod
    async def find_by_number(self, room_number: str) -> Room | None: ...

    @abstractmethod
    async def count_by_status(self) -> dict[int, int]:
        """Return {status_code: count} for all rooms."""
        ...

    @abstractmethod
    async def list_all(self) -> list["Room"]:
        """Full-table dump. Use only for admin export."""
