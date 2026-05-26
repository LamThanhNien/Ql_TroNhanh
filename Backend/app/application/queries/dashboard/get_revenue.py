"""Dashboard revenue query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork


@dataclass
class GetRevenueQuery:
    year: int
    quarter: int | None = None


@dataclass
class MonthlyRevenue:
    month: int
    total: float
    paid: float
    unpaid: float


class GetRevenueHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetRevenueQuery) -> list[MonthlyRevenue]:
        months = list(range(1, 13))
        if query.quarter:
            start = (query.quarter - 1) * 3 + 1
            months = list(range(start, start + 3))

        results = []
        for m in months:
            total, paid = await self.uow.bills.monthly_totals(query.year, m)
            results.append(MonthlyRevenue(
                month=m, total=total, paid=paid, unpaid=total - paid,
            ))
        return results
