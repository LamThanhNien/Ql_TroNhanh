"""Dashboard unpaid summary query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork


@dataclass
class UnpaidSummary:
    unpaid_count: int
    unpaid_amount: float


class GetUnpaidSummaryQuery:
    pass


class GetUnpaidSummaryHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetUnpaidSummaryQuery) -> UnpaidSummary:
        count, amount = await self.uow.bills.sum_unpaid()
        return UnpaidSummary(unpaid_count=count, unpaid_amount=amount)
