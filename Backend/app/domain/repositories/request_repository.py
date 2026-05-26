"""Request repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.request import MaintenanceRequest
from app.domain.repositories.base import IRepository


class IRequestRepository(IRepository[MaintenanceRequest]):
    @abstractmethod
    async def count_pending(self) -> int:
        """Count requests with status == 0 (pending)."""
        ...

    @abstractmethod
    async def list_by_customer(self, customer_id: int) -> list["MaintenanceRequest"]:
        """Return all requests for a customer, ordered by request_id desc."""
