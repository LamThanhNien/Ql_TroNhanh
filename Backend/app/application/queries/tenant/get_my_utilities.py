"""Tenant my-utilities query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.utility_reading import UtilityReading
from app.domain.exceptions import NotFoundError


@dataclass
class GetMyUtilitiesQuery:
    account_id: int


class GetMyUtilitiesHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyUtilitiesQuery) -> list[UtilityReading]:
        customer = await self.uow.customers.find_by_account_id(query.account_id)
        if not customer:
            raise NotFoundError("Customer", query.account_id)

        contract = await self.uow.contracts.find_active_by_customer(customer.customer_id)
        if not contract:
            return []

        return await self.uow.utility_readings.list_by_room(contract.room_id)
