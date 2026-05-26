"""Get bill with details + payments query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill
from app.domain.entities.payment import Payment
from app.domain.exceptions import NotFoundError


@dataclass
class GetBillDetailsQuery:
    bill_id: int


@dataclass
class BillDetailsResult:
    bill: Bill
    payments: list[Payment]
    total_paid: float


class GetBillDetailsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetBillDetailsQuery) -> BillDetailsResult:
        bill = await self.uow.bills.get(query.bill_id)
        if not bill:
            raise NotFoundError("Bill", query.bill_id)
        payments = await self.uow.payments.find_by_bill(query.bill_id)
        total_paid = await self.uow.payments.sum_paid_for_bill(query.bill_id)
        return BillDetailsResult(
            bill=bill, payments=payments, total_paid=total_paid,
        )
