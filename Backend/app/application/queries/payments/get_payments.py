"""Payment queries + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.payment import Payment
from app.domain.exceptions import NotFoundError


@dataclass
class GetPaymentsQuery:
    page: int = 1
    page_size: int = 10
    bill_id: int | None = None
    status: int | None = None
    search: str | None = None


@dataclass
class GetPaymentsResult:
    payments: list[Payment]
    total: int


class GetPaymentsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetPaymentsQuery) -> GetPaymentsResult:
        filters: dict = {}
        if query.bill_id is not None:
            filters["bill_id"] = query.bill_id
        if query.status is not None:
            filters["status"] = query.status
        if query.search:
            filters["search"] = query.search
        payments, total = await self.uow.payments.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetPaymentsResult(payments=payments, total=total)


@dataclass
class GetPaymentQuery:
    payment_id: int


class GetPaymentHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetPaymentQuery) -> Payment:
        payment = await self.uow.payments.get(query.payment_id)
        if not payment:
            raise NotFoundError("Payment", query.payment_id)
        return payment
