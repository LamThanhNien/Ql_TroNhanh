"""Signature repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.contract_signature import ContractSignature
from app.domain.repositories.base import IRepository


class ISignatureRepository(IRepository[ContractSignature]):
    @abstractmethod
    async def find_by_contract(self, contract_id: int) -> list[ContractSignature]: ...

    @abstractmethod
    async def find_by_contract_and_role(self, contract_id: int, signer_role: int) -> ContractSignature | None: ...

    @abstractmethod
    async def find_pending(self, contract_id: int, signer_id: int) -> ContractSignature | None:
        """Find signature that hasn't been OTP-verified yet."""
        ...
