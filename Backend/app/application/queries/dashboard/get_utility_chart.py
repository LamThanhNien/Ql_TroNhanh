"""Dashboard utility chart query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork


@dataclass
class GetUtilityChartQuery:
    year: int


@dataclass
class MonthlyUtility:
    month: int
    electric_usage: float
    water_usage: float


class GetUtilityChartHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetUtilityChartQuery) -> list[MonthlyUtility]:
        results = []
        for m in range(1, 13):
            electric, water = await self.uow.utility_readings.sum_usage_by_month(
                query.year, m,
            )
            results.append(MonthlyUtility(
                month=m, electric_usage=electric, water_usage=water,
            ))
        return results
