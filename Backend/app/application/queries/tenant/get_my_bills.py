"""Tenant my-bills queries + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill
from app.domain.entities.payment import Payment
from app.domain.exceptions import NotFoundError


@dataclass
class GetMyBillsQuery:
    account_id: int
    page: int = 1
    page_size: int = 20


@dataclass
class GetMyBillsResult:
    bills: list[Bill]
    total: int


class GetMyBillsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyBillsQuery) -> GetMyBillsResult:
        customer = await self.uow.customers.find_by_account_id(query.account_id)
        if not customer:
            raise NotFoundError("Customer", query.account_id)

        # Fetch all bills for this customer in one query (ordered by bill_id desc)
        all_bills = await self.uow.bills.list_by_customer(customer.customer_id)

        # Paginate in memory
        total = len(all_bills)
        start = (query.page - 1) * query.page_size
        end = start + query.page_size
        return GetMyBillsResult(bills=all_bills[start:end], total=total)


@dataclass
class GetMyBillDetailQuery:
    account_id: int
    bill_id: int


@dataclass
class MyBillDetailResult:
    bill: Bill
    payments: list[Payment]


class GetMyBillDetailHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyBillDetailQuery) -> MyBillDetailResult:
        customer = await self.uow.customers.find_by_account_id(query.account_id)
        if not customer:
            raise NotFoundError("Customer", query.account_id)

        bill = await self.uow.bills.get(query.bill_id)
        if not bill:
            raise NotFoundError("Bill", query.bill_id)

        # Verify this bill belongs to the customer's contract
        contract = await self.uow.contracts.get(bill.contract_id)
        if not contract or contract.customer_id != customer.customer_id:
            raise NotFoundError("Bill", query.bill_id)

        payments = await self.uow.payments.find_by_bill(query.bill_id)

        return MyBillDetailResult(bill=bill, payments=payments)
