"""SQLAlchemy implementation of IContractRepository — tenant-scoped."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select

from app.domain.entities.contract import Contract as ContractEntity
from app.domain.repositories.contract_repository import IContractRepository
from app.infrastructure.database.models.contract import Contract
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyContractRepository(
    TenantScopedSqlAlchemyRepository[ContractEntity], IContractRepository
):
    model_class = Contract
    pk_field = "contract_id"

    def _to_entity(self, model: Contract) -> ContractEntity:
        entity = object.__new__(ContractEntity)
        entity.contract_id = model.contract_id
        entity.landlord_account_id = model.landlord_account_id
        entity.customer_id = model.customer_id
        entity.room_id = model.room_id
        entity.start_date = model.start_date
        entity.end_date = model.end_date
        entity.deposit = model.deposit
        entity.status = model.status
        entity.note = model.note
        entity.tax_mode = model.tax_mode or "LANDLORD_BEARS"
        entity.content_hash = model.content_hash
        entity.version = model.version or 1
        entity.max_debt_months = int(model.max_debt_months or 0)
        entity.landlord_signed_at = model.landlord_signed_at
        entity.created_date = model.created_date
        entity.updated_date = model.updated_date
        entity.events = []
        return entity

    def _to_model(self, entity: ContractEntity) -> Contract:
        return Contract(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            customer_id=entity.customer_id,
            room_id=entity.room_id,
            start_date=entity.start_date,
            end_date=entity.end_date,
            deposit=entity.deposit,
            status=entity.status,
            note=entity.note,
            tax_mode=entity.tax_mode or "LANDLORD_BEARS",
            content_hash=entity.content_hash,
            version=entity.version or 1,
            max_debt_months=int(getattr(entity, "max_debt_months", 0) or 0),
            landlord_signed_at=getattr(entity, "landlord_signed_at", None),
        )

    def _update_model(self, model: Contract, entity: ContractEntity):
        model.customer_id = entity.customer_id
        model.room_id = entity.room_id
        model.start_date = entity.start_date
        model.end_date = entity.end_date
        model.deposit = entity.deposit
        model.status = entity.status
        model.note = entity.note
        model.tax_mode = entity.tax_mode or "LANDLORD_BEARS"
        model.content_hash = entity.content_hash
        model.version = entity.version or 1
        model.max_debt_months = int(getattr(entity, "max_debt_months", 0) or 0)
        model.landlord_signed_at = getattr(entity, "landlord_signed_at", None)

    async def find_active_by_customer(self, customer_id: int) -> ContractEntity | None:
        stmt = select(Contract).where(
            Contract.customer_id == customer_id,
            Contract.status.in_([
                ContractEntity.STATUS_DRAFT,
                ContractEntity.STATUS_LANDLORD_SIGNED,
                ContractEntity.STATUS_ACTIVE,
            ]),
        ).order_by(Contract.status.desc())
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_active_by_room(self, room_id: int) -> ContractEntity | None:
        stmt = (
            select(Contract)
            .where(
                Contract.room_id == room_id,
                Contract.status.in_([
                    ContractEntity.STATUS_LANDLORD_SIGNED,
                    ContractEntity.STATUS_ACTIVE,
                ]),
            )
            .order_by(Contract.created_date.desc())
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_all_active_by_room(self, room_id: int) -> list[ContractEntity]:
        stmt = select(Contract).where(
            Contract.room_id == room_id,
            Contract.status == ContractEntity.STATUS_ACTIVE,
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_expiring(self, within_days: int = 30) -> list[ContractEntity]:
        deadline = date.today() + timedelta(days=within_days)
        stmt = select(Contract).where(
            Contract.status == ContractEntity.STATUS_ACTIVE,
            Contract.end_date <= deadline,
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_all_active(self) -> list[ContractEntity]:
        stmt = select(Contract).where(Contract.status == ContractEntity.STATUS_ACTIVE)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_for_customer(self, contract_id: int, customer_id: int) -> ContractEntity | None:
        stmt = select(Contract).where(
            Contract.contract_id == contract_id,
            Contract.customer_id == customer_id,
        )
        stmt = self._apply_tenant_filter(stmt)
        m = (await self.session.execute(stmt)).scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def list_by_customer(self, customer_id: int) -> list[ContractEntity]:
        stmt = select(Contract).where(
            Contract.customer_id == customer_id,
        ).order_by(Contract.created_date.desc())
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]
