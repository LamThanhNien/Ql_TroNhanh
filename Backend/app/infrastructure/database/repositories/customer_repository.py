"""SQLAlchemy implementation of ICustomerRepository — tenant-scoped."""

from __future__ import annotations

from sqlalchemy import select

from app.domain.entities.customer import Customer as CustomerEntity
from app.domain.repositories.customer_repository import ICustomerRepository
from app.infrastructure.database.models.customer import Customer
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyCustomerRepository(
    TenantScopedSqlAlchemyRepository[CustomerEntity], ICustomerRepository
):
    model_class = Customer
    pk_field = "customer_id"

    def _to_entity(self, model: Customer) -> CustomerEntity:
        return CustomerEntity(
            customer_id=model.customer_id,
            landlord_account_id=model.landlord_account_id,
            full_name=model.full_name,
            phone=model.phone,
            email=model.email,
            cccd=model.cccd,
            date_of_birth=model.date_of_birth,
            gender=model.gender,
            place_of_origin=model.place_of_origin,
            address=model.address,
            permanent_address=model.permanent_address,
            account_id=model.account_id,
            created_date=model.created_date,
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: CustomerEntity) -> Customer:
        return Customer(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            full_name=entity.full_name,
            phone=entity.phone,
            email=entity.email,
            cccd=entity.cccd,
            address=entity.address,
            date_of_birth=entity.date_of_birth,
            gender=entity.gender,
            place_of_origin=entity.place_of_origin,
            permanent_address=entity.permanent_address,
            account_id=entity.account_id,
        )

    def _update_model(self, model: Customer, entity: CustomerEntity):
        model.full_name = entity.full_name
        model.phone = entity.phone
        model.email = entity.email
        model.cccd = entity.cccd
        model.date_of_birth = entity.date_of_birth
        model.gender = entity.gender
        model.place_of_origin = entity.place_of_origin
        model.address = entity.address
        model.permanent_address = entity.permanent_address
        model.account_id = entity.account_id

    async def list_all(self):
        stmt = select(Customer).order_by(Customer.customer_id)
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]

    async def find_by_account_id(self, account_id: int) -> CustomerEntity | None:
        """Account → customer lookup. Bypasses tenant filter — used at login
        time BEFORE the tenant scope is resolved (chicken-and-egg). Safe because
        the only consumer is dependencies.get_current_user."""
        stmt = select(Customer).where(Customer.account_id == account_id)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None
