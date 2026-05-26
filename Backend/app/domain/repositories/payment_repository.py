"""Payment repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.payment import Payment
from app.domain.repositories.base import IRepository


class IPaymentRepository(IRepository[Payment]):
    @abstractmethod
    async def find_by_bill(self, bill_id: int) -> list[Payment]: ...

    @abstractmethod
    async def sum_paid_for_bill(self, bill_id: int) -> float: ...

    @abstractmethod
    async def sum_confirmed_for_month(self, year: int, month: int) -> float:
        """Sum of confirmed payments for a given month."""
        ...

    @abstractmethod
    async def find_by_sepay_tx_id(self, tx_id: int) -> Payment | None:
        """Look up Payment by SePay webhook idempotency key. Used to dedup."""
        ...
