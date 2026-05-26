"""List bills query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill


@dataclass
class GetBillsQuery:
    page: int = 1
    page_size: int = 10
    contract_id: int | None = None
    month: int | None = None
    year: int | None = None
    status: int | None = None
    room_id: int | None = None
    search: str | None = None


@dataclass
class GetBillsResult:
    bills: list[Bill]
    total: int


class GetBillsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetBillsQuery) -> GetBillsResult:
        filters: dict = {}
        if query.contract_id is not None:
            filters["contract_id"] = query.contract_id
        if query.month is not None:
            filters["month"] = query.month
        if query.year is not None:
            filters["year"] = query.year
        if query.status is not None:
            filters["status"] = query.status
        if query.room_id is not None:
            filters["room_id"] = query.room_id
        if query.search:
            filters["search"] = query.search
        bills, total = await self.uow.bills.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetBillsResult(bills=bills, total=total)
