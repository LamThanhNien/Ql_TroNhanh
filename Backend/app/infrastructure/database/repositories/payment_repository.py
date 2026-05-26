"""SQLAlchemy implementation of IPaymentRepository — tenant-scoped."""

from __future__ import annotations

from sqlalchemy import select, func as sa_func

from app.domain.entities.payment import Payment as PaymentEntity
from app.domain.repositories.payment_repository import IPaymentRepository
from app.infrastructure.database.models.payment import Payment
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyPaymentRepository(
    TenantScopedSqlAlchemyRepository[PaymentEntity], IPaymentRepository
):
    model_class = Payment
    pk_field = "payment_id"

    def _to_entity(self, model: Payment) -> PaymentEntity:
        return PaymentEntity(
            payment_id=model.payment_id,
            landlord_account_id=model.landlord_account_id,
            bill_id=model.bill_id,
            amount_paid=model.amount_paid,
            payment_method=model.payment_method,
            status=model.status,
            transaction_ref=model.transaction_ref,
            note=model.note,
            customer_id=model.customer_id,
            payment_origin=model.payment_origin,
            sepay_tx_id=model.sepay_tx_id,
            created_date=model.created_date,
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: PaymentEntity) -> Payment:
        return Payment(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            bill_id=entity.bill_id,
            customer_id=entity.customer_id,
            amount_paid=entity.amount_paid,
            payment_method=entity.payment_method,
            status=entity.status,
            transaction_ref=entity.transaction_ref,
            note=entity.note,
            payment_origin=entity.payment_origin,
            sepay_tx_id=entity.sepay_tx_id,
        )

    def _update_model(self, model: Payment, entity: PaymentEntity):
        model.amount_paid = entity.amount_paid
        model.payment_method = entity.payment_method
        model.status = entity.status
        model.transaction_ref = entity.transaction_ref
        model.note = entity.note

    async def find_by_bill(self, bill_id: int) -> list[PaymentEntity]:
        stmt = select(Payment).where(Payment.bill_id == bill_id)
        stmt = self._apply_optional_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_by_sepay_tx_id(self, tx_id: int) -> PaymentEntity | None:
        """Idempotency lookup for SePay webhook. Cross-tenant — webhook is
        anonymous (no JWT scope) and must see all Payment rows to dedup."""
        stmt = select(Payment).where(Payment.sepay_tx_id == tx_id)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def sum_paid_for_bill(self, bill_id: int) -> float:
        stmt = select(sa_func.coalesce(sa_func.sum(Payment.amount_paid), 0)).where(
            Payment.bill_id == bill_id,
            Payment.status == 1,  # SUCCESS
        )
        stmt = self._apply_optional_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return float(result.scalar() or 0)

    async def sum_confirmed_for_month(self, year: int, month: int) -> float:
        from sqlalchemy import cast, String
        month_str = f"{year}-{month:02d}"
        stmt = select(sa_func.coalesce(sa_func.sum(Payment.amount_paid), 0)).where(
            Payment.status == 1,
            cast(Payment.created_date, String).like(f"{month_str}%"),
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return float(result.scalar() or 0)
