"""Tenant my-requests query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.request import MaintenanceRequest
from app.domain.exceptions import NotFoundError


@dataclass
class GetMyRequestsQuery:
    account_id: int


class GetMyRequestsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyRequestsQuery) -> list[MaintenanceRequest]:
        customer = await self.uow.customers.find_by_account_id(query.account_id)
        if not customer:
            raise NotFoundError("Customer", query.account_id)

        return await self.uow.requests.list_by_customer(customer.customer_id)
