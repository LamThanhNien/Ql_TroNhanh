"""Get single contract query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract
from app.domain.exceptions import NotFoundError


@dataclass
class GetContractQuery:
    contract_id: int


class GetContractHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetContractQuery) -> Contract:
        contract = await self.uow.contracts.get(query.contract_id)
        if not contract:
            raise NotFoundError("Contract", query.contract_id)
        return contract
