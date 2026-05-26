"""Tenant my-profile query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.entities.customer import Customer
from app.domain.exceptions import NotFoundError


@dataclass
class GetMyProfileQuery:
    account_id: int


@dataclass
class MyProfileResult:
    customer: Customer
    username: str


class GetMyProfileHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyProfileQuery) -> MyProfileResult:
        account = await self.uow.accounts.get(query.account_id)
        if not account:
            raise NotFoundError("Account", query.account_id)

        customer = await self.uow.customers.find_by_account_id(query.account_id)
        if not customer:
            raise NotFoundError("Customer", query.account_id)

        return MyProfileResult(
            customer=customer,
            username=account.username,
        )
