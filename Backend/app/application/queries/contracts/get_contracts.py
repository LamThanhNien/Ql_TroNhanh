"""List contracts query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract


@dataclass
class GetContractsQuery:
    page: int = 1
    page_size: int = 10
    status: int | None = None
    room_id: int | None = None
    customer_id: int | None = None
    search: str | None = None


@dataclass
class GetContractsResult:
    contracts: list[Contract]
    total: int


class GetContractsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetContractsQuery) -> GetContractsResult:
        filters: dict = {}
        if query.status is not None:
            filters["status"] = query.status
        if query.room_id is not None:
            filters["room_id"] = query.room_id
        if query.customer_id is not None:
            filters["customer_id"] = query.customer_id
        if query.search:
            filters["search"] = query.search
        contracts, total = await self.uow.contracts.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetContractsResult(contracts=contracts, total=total)
