"""Dashboard summary query + handler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.unit_of_work import IUnitOfWork


@dataclass
class DashboardSummary:
    total_rooms: int
    occupied_rooms: int
    empty_rooms: int
    maintenance_rooms: int
    total_customers: int
    active_contracts: int
    revenue_this_month: float
    unpaid_bills: int
    unpaid_amount: float
    pending_requests: int


class GetSummaryQuery:
    pass


class GetSummaryHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetSummaryQuery) -> DashboardSummary:
        today = date.today()

        # Room counts by status
        status_counts = await self.uow.rooms.count_by_status()
        empty = status_counts.get(0, 0)
        occupied = status_counts.get(1, 0)
        maintenance = status_counts.get(2, 0)
        total_rooms = sum(status_counts.values())

        # Total customers
        _, total_customers = await self.uow.customers.list(
            filters=None, page=1, page_size=1,
        )

        # Active contracts (status=2 in new system)
        _, active_contracts = await self.uow.contracts.list(
            filters={"status": 2}, page=1, page_size=1,
        )

        # Revenue this month (confirmed payments)
        revenue = await self.uow.payments.sum_confirmed_for_month(
            today.year, today.month,
        )

        # Unpaid bills
        unpaid_count, unpaid_amount = await self.uow.bills.sum_unpaid()

        # Pending requests
        pending_requests = await self.uow.requests.count_pending()

        return DashboardSummary(
            total_rooms=total_rooms,
            occupied_rooms=occupied,
            empty_rooms=empty,
            maintenance_rooms=maintenance,
            total_customers=total_customers,
            active_contracts=active_contracts,
            revenue_this_month=revenue,
            unpaid_bills=unpaid_count,
            unpaid_amount=unpaid_amount,
            pending_requests=pending_requests,
        )
