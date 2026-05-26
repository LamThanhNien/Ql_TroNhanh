"""SQLAlchemy implementation of IOTPRepository."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select, update

from app.domain.entities.otp_verification import OTPVerification as OTPEntity
from app.domain.repositories.otp_repository import IOTPRepository
from app.infrastructure.database.models.otp_verification import OTPVerificationModel
from app.infrastructure.database.repositories.base import SqlAlchemyRepository


class SqlAlchemyOTPRepository(SqlAlchemyRepository[OTPEntity], IOTPRepository):
    model_class = OTPVerificationModel
    pk_field = "otp_id"

    def _to_entity(self, model: OTPVerificationModel) -> OTPEntity:
        return OTPEntity(
            otp_id=model.otp_id,
            account_id=model.account_id,
            contract_id=model.contract_id,
            otp_hash=model.otp_hash,
            purpose=model.purpose,
            expires_at=model.expires_at,
            used=model.used,
            created_at=model.created_at,
        )

    def _to_model(self, entity: OTPEntity) -> OTPVerificationModel:
        return OTPVerificationModel(
            account_id=entity.account_id,
            contract_id=entity.contract_id,
            otp_hash=entity.otp_hash,
            purpose=entity.purpose,
            expires_at=entity.expires_at,
            used=entity.used,
        )

    def _update_model(self, model: OTPVerificationModel, entity: OTPEntity):
        model.used = entity.used

    async def find_pending(
        self, account_id: int, contract_id: int, purpose: str = "contract_sign"
    ) -> OTPEntity | None:
        stmt = (
            select(OTPVerificationModel)
            .where(
                OTPVerificationModel.account_id == account_id,
                OTPVerificationModel.contract_id == contract_id,
                OTPVerificationModel.purpose == purpose,
                OTPVerificationModel.used == False,  # noqa: E712
            )
            .order_by(OTPVerificationModel.created_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def invalidate_all(
        self, account_id: int, contract_id: int, purpose: str = "contract_sign"
    ) -> None:
        stmt = (
            update(OTPVerificationModel)
            .where(
                OTPVerificationModel.account_id == account_id,
                OTPVerificationModel.contract_id == contract_id,
                OTPVerificationModel.purpose == purpose,
                OTPVerificationModel.used == False,  # noqa: E712
            )
            .values(used=True)
        )
        await self.session.execute(stmt)
        await self.session.flush()
