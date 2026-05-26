"""Get unpaid bills query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill


@dataclass
class GetUnpaidBillsQuery:
    page: int = 1
    page_size: int = 10


@dataclass
class GetUnpaidBillsResult:
    bills: list[Bill]
    total: int


class GetUnpaidBillsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetUnpaidBillsQuery) -> GetUnpaidBillsResult:
        bills, total = await self.uow.bills.find_unpaid(
            page=query.page, page_size=query.page_size,
        )
        return GetUnpaidBillsResult(bills=bills, total=total)
