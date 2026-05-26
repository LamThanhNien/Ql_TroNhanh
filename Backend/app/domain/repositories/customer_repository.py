"""Customer repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.customer import Customer
from app.domain.repositories.base import IRepository


class ICustomerRepository(IRepository[Customer]):
    @abstractmethod
    async def find_by_account_id(self, account_id: int) -> Customer | None: ...

    @abstractmethod
    async def list_all(self) -> list["Customer"]:
        """Full-table dump. Use only for admin export."""
