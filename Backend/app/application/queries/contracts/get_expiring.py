"""Get expiring contracts query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract


@dataclass
class GetExpiringContractsQuery:
    within_days: int = 30


class GetExpiringContractsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetExpiringContractsQuery) -> list[Contract]:
        return await self.uow.contracts.find_expiring(query.within_days)
