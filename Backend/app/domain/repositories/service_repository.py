"""Service repository interface."""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass

from app.domain.entities.service import Service
from app.domain.repositories.base import IRepository


@dataclass(frozen=True)
class RoomServiceAssignment:
    """Service assigned to a specific room, with optional per-room price override."""

    service: Service
    assigned_price: float | None


class IServiceRepository(IRepository[Service]):
    @abstractmethod
    async def list_active_all(self) -> list[Service]:
        """Return all services ordered by service_id (bounded full-table dump)."""

    @abstractmethod
    async def list_for_room(self, room_id: int) -> list[RoomServiceAssignment]:
        """Return services attached to a room with the per-room price override.

        ``assigned_price`` is None when no override is set — bill generation
        should fall back to ``service.unit_price`` in that case.
        """
