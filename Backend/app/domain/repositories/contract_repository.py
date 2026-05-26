"""Contract repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.contract import Contract
from app.domain.repositories.base import IRepository


class IContractRepository(IRepository[Contract]):
    @abstractmethod
    async def find_active_by_customer(self, customer_id: int) -> Contract | None: ...

    @abstractmethod
    async def find_active_by_room(self, room_id: int) -> Contract | None: ...

    @abstractmethod
    async def find_all_active_by_room(self, room_id: int) -> list[Contract]: ...

    @abstractmethod
    async def find_expiring(self, within_days: int = 30) -> list[Contract]: ...

    @abstractmethod
    async def find_all_active(self) -> list[Contract]: ...

    @abstractmethod
    async def find_for_customer(self, contract_id: int, customer_id: int) -> "Contract | None":
        """Return the contract iff it belongs to the given customer."""

    @abstractmethod
    async def list_by_customer(self, customer_id: int) -> list["Contract"]:
        """Return all contracts for a customer, ordered newest first."""
