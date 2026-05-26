"""Account queries + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import NotFoundError


@dataclass
class GetAccountsQuery:
    page: int = 1
    page_size: int = 10
    role: int | None = None
    status: int | None = None
    search: str | None = None


@dataclass
class GetAccountsResult:
    accounts: list[Account]
    total: int


class GetAccountsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetAccountsQuery) -> GetAccountsResult:
        filters: dict = {}
        if query.role is not None:
            filters["role"] = query.role
        if query.status is not None:
            filters["status"] = query.status
        if query.search:
            filters["search"] = query.search
        accounts, total = await self.uow.accounts.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetAccountsResult(accounts=accounts, total=total)


@dataclass
class GetAccountQuery:
    account_id: int


class GetAccountHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetAccountQuery) -> Account:
        account = await self.uow.accounts.get(query.account_id)
        if not account:
            raise NotFoundError("Account", query.account_id)
        return account
