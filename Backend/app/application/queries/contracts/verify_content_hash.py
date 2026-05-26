"""Verify contract content_hash — independent tamper check."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError


@dataclass
class VerifyContentHashQuery:
    contract_id: int


@dataclass
class VerifyContentHashResult:
    contract_id: int
    stored_hash: str | None
    computed_hash: str
    valid: bool
    version: int


class VerifyContentHashHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, q: VerifyContentHashQuery) -> VerifyContentHashResult:
        contract = await self.uow.contracts.get(q.contract_id)
        if not contract:
            raise NotFoundError("Contract", q.contract_id)
        computed = contract.compute_content_hash()
        return VerifyContentHashResult(
            contract_id=contract.contract_id,
            stored_hash=contract.content_hash,
            computed_hash=computed,
            valid=(contract.content_hash == computed) if contract.content_hash else False,
            version=contract.version,
        )
