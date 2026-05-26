"""SQLAlchemy implementation of IServiceRepository — tenant-scoped."""

from __future__ import annotations

from sqlalchemy import select

from app.domain.entities.service import Service as ServiceEntity
from app.domain.repositories.service_repository import IServiceRepository, RoomServiceAssignment
from app.infrastructure.database.models.room_service import RoomService
from app.infrastructure.database.models.service import Service
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyServiceRepository(
    TenantScopedSqlAlchemyRepository[ServiceEntity], IServiceRepository
):
    model_class = Service
    pk_field = "service_id"

    def _to_entity(self, model: Service) -> ServiceEntity:
        return ServiceEntity(
            service_id=model.service_id,
            landlord_account_id=model.landlord_account_id,
            service_name=model.service_name,
            unit_price=model.unit_price,
            unit=model.unit,
            description=model.description,
            created_date=model.created_date,
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: ServiceEntity) -> Service:
        return Service(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            service_name=entity.service_name,
            unit_price=entity.unit_price,
            unit=entity.unit,
            description=entity.description,
        )

    def _update_model(self, model: Service, entity: ServiceEntity):
        model.service_name = entity.service_name
        model.unit_price = entity.unit_price
        model.unit = entity.unit
        model.description = entity.description

    async def list_active_all(self) -> list[ServiceEntity]:
        stmt = select(Service).order_by(Service.service_id)
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]

    async def list_for_room(self, room_id: int) -> list[RoomServiceAssignment]:
        stmt = (
            select(Service, RoomService.assigned_price)
            .join(RoomService, RoomService.service_id == Service.service_id)
            .where(RoomService.room_id == room_id)
            .order_by(Service.service_id)
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        assignments: list[RoomServiceAssignment] = []
        for service_model, assigned_price in result.all():
            price = float(assigned_price) if assigned_price is not None else None
            assignments.append(
                RoomServiceAssignment(
                    service=self._to_entity(service_model),
                    assigned_price=price,
                )
            )
        return assignments
