"""Get contract signature status query + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract_signature import ContractSignature
from app.domain.exceptions import NotFoundError


@dataclass
class GetSignatureStatusQuery:
    contract_id: int


@dataclass
class SignatureStatusResult:
    contract_id: int
    contract_status: int
    landlord_signature: ContractSignature | None
    tenant_signature: ContractSignature | None
    landlord_signed: bool
    tenant_signed: bool


class GetSignatureStatusHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetSignatureStatusQuery) -> SignatureStatusResult:
        contract = await self.uow.contracts.get(query.contract_id)
        if not contract:
            raise NotFoundError("Contract", query.contract_id)

        signatures = await self.uow.signatures.find_by_contract(query.contract_id)

        landlord_sig = None
        tenant_sig = None
        for sig in signatures:
            if sig.signer_role == ContractSignature.ROLE_LANDLORD:
                landlord_sig = sig
            elif sig.signer_role == ContractSignature.ROLE_TENANT:
                tenant_sig = sig

        return SignatureStatusResult(
            contract_id=query.contract_id,
            contract_status=contract.status,
            landlord_signature=landlord_sig,
            tenant_signature=tenant_sig,
            landlord_signed=landlord_sig is not None and landlord_sig.is_verified,
            tenant_signed=tenant_sig is not None and tenant_sig.is_verified,
        )
