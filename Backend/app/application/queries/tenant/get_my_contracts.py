"""Tenant my-contracts query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract
from app.domain.exceptions import NotFoundError


@dataclass
class GetMyContractsQuery:
    account_id: int


class GetMyContractsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyContractsQuery) -> list[Contract]:
        customer = await self.uow.customers.find_by_account_id(query.account_id)
        if not customer:
            raise NotFoundError("Customer", query.account_id)

        return await self.uow.contracts.list_by_customer(customer.customer_id)
