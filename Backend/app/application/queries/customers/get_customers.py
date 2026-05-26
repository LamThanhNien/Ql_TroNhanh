"""Customer queries + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.customer import Customer
from app.domain.exceptions import NotFoundError


@dataclass
class GetCustomersQuery:
    page: int = 1
    page_size: int = 10
    search: str | None = None


@dataclass
class GetCustomersResult:
    customers: list[Customer]
    total: int


class GetCustomersHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetCustomersQuery) -> GetCustomersResult:
        filters: dict = {}
        if query.search:
            filters["search"] = query.search
        customers, total = await self.uow.customers.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetCustomersResult(customers=customers, total=total)


@dataclass
class GetCustomerQuery:
    customer_id: int


class GetCustomerHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetCustomerQuery) -> Customer:
        customer = await self.uow.customers.get(query.customer_id)
        if not customer:
            raise NotFoundError("Customer", query.customer_id)
        return customer
