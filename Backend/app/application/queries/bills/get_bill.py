"""Get single bill query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill
from app.domain.exceptions import NotFoundError


@dataclass
class GetBillQuery:
    bill_id: int


class GetBillHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetBillQuery) -> Bill:
        bill = await self.uow.bills.get(query.bill_id)
        if not bill:
            raise NotFoundError("Bill", query.bill_id)
        return bill
