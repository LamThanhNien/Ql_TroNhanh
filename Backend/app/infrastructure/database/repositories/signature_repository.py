"""SQLAlchemy implementation of ISignatureRepository."""

from __future__ import annotations

from sqlalchemy import select

from app.domain.entities.contract_signature import ContractSignature as SigEntity
from app.domain.repositories.signature_repository import ISignatureRepository
from app.infrastructure.database.models.contract_signature import ContractSignatureModel
from app.infrastructure.database.repositories.base import SqlAlchemyRepository


class SqlAlchemySignatureRepository(SqlAlchemyRepository[SigEntity], ISignatureRepository):
    model_class = ContractSignatureModel
    pk_field = "signature_id"

    def _to_entity(self, model: ContractSignatureModel) -> SigEntity:
        return SigEntity(
            signature_id=model.signature_id,
            contract_id=model.contract_id,
            signer_id=model.signer_id,
            signer_role=model.signer_role,
            signature_image=model.signature_image,
            otp_hash=model.otp_hash,
            otp_verified_at=model.otp_verified_at,
            signer_ip=model.signer_ip,
            signer_user_agent=model.signer_user_agent,
            signed_at=model.signed_at,
        )

    def _to_model(self, entity: SigEntity) -> ContractSignatureModel:
        return ContractSignatureModel(
            contract_id=entity.contract_id,
            signer_id=entity.signer_id,
            signer_role=entity.signer_role,
            signature_image=entity.signature_image,
            otp_hash=entity.otp_hash,
            otp_verified_at=entity.otp_verified_at,
            signer_ip=entity.signer_ip,
            signer_user_agent=entity.signer_user_agent,
        )

    def _update_model(self, model: ContractSignatureModel, entity: SigEntity):
        model.otp_hash = entity.otp_hash
        model.otp_verified_at = entity.otp_verified_at
        model.signer_ip = entity.signer_ip
        model.signer_user_agent = entity.signer_user_agent

    async def find_by_contract(self, contract_id: int) -> list[SigEntity]:
        stmt = select(ContractSignatureModel).where(
            ContractSignatureModel.contract_id == contract_id
        )
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_by_contract_and_role(self, contract_id: int, signer_role: int) -> SigEntity | None:
        stmt = select(ContractSignatureModel).where(
            ContractSignatureModel.contract_id == contract_id,
            ContractSignatureModel.signer_role == signer_role,
        )
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_pending(self, contract_id: int, signer_id: int) -> SigEntity | None:
        stmt = select(ContractSignatureModel).where(
            ContractSignatureModel.contract_id == contract_id,
            ContractSignatureModel.signer_id == signer_id,
            ContractSignatureModel.otp_verified_at.is_(None),
        )
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None
