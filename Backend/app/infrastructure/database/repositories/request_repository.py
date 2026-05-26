"""SQLAlchemy implementation of IRequestRepository — tenant-scoped."""

from __future__ import annotations

from sqlalchemy import select, func as sa_func

from app.domain.entities.request import MaintenanceRequest as RequestEntity
from app.domain.repositories.request_repository import IRequestRepository
from app.infrastructure.database.models.request import Request
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyRequestRepository(
    TenantScopedSqlAlchemyRepository[RequestEntity], IRequestRepository
):
    model_class = Request
    pk_field = "request_id"

    def _to_entity(self, model: Request) -> RequestEntity:
        return RequestEntity(
            request_id=model.request_id,
            landlord_account_id=model.landlord_account_id,
            customer_id=model.customer_id,
            room_id=model.room_id,
            content=model.content,
            status=model.status,
            response=model.response,
            created_date=model.created_date,
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: RequestEntity) -> Request:
        return Request(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            customer_id=entity.customer_id,
            room_id=entity.room_id,
            content=entity.content,
            status=entity.status,
            response=entity.response,
        )

    def _update_model(self, model: Request, entity: RequestEntity):
        model.content = entity.content
        model.status = entity.status
        model.response = entity.response

    async def count_pending(self) -> int:
        stmt = select(sa_func.count(Request.request_id)).where(Request.status == 0)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return int(result.scalar() or 0)

    async def list_by_customer(self, customer_id: int) -> list[RequestEntity]:
        stmt = select(Request).where(
            Request.customer_id == customer_id,
        ).order_by(Request.request_id.desc())
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]
