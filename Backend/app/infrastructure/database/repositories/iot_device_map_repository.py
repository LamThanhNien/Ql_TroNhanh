"""SQLAlchemy repository for IoT device-room mappings — tenant-scoped."""

from __future__ import annotations

from sqlalchemy import select

from app.domain.entities.iot_device_map import IotDeviceMap
from app.domain.repositories.iot_device_map_repository import IIotDeviceMapRepository
from app.infrastructure.database.models.iot_device_map import IotDeviceMapModel
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyIotDeviceMapRepository(
    TenantScopedSqlAlchemyRepository[IotDeviceMap], IIotDeviceMapRepository
):
    model_class = IotDeviceMapModel
    pk_field = "id"

    def _to_entity(self, model: IotDeviceMapModel) -> IotDeviceMap:
        return IotDeviceMap(
            id=model.id,
            landlord_account_id=model.landlord_account_id,
            device_id=model.device_id,
            room_id=model.room_id,
            label=model.label,
            is_active=model.is_active,
            service_enabled=getattr(model, "service_enabled", True),
            created_date=model.created_date,
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: IotDeviceMap) -> IotDeviceMapModel:
        return IotDeviceMapModel(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            device_id=entity.device_id,
            room_id=entity.room_id,
            label=entity.label,
            is_active=entity.is_active,
            service_enabled=entity.service_enabled,
        )

    def _update_model(self, model: IotDeviceMapModel, entity: IotDeviceMap):
        model.device_id = entity.device_id
        model.room_id = entity.room_id
        model.label = entity.label
        model.is_active = entity.is_active
        model.service_enabled = entity.service_enabled

    async def find_by_device_id(self, device_id: str) -> IotDeviceMap | None:
        # device_id is globally unique — needed for IoT ingestion (which has no
        # JWT scope), so use optional filter.
        stmt = select(IotDeviceMapModel).where(IotDeviceMapModel.device_id == device_id)
        stmt = self._apply_optional_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_by_room_id(self, room_id: int) -> list[IotDeviceMap]:
        stmt = select(IotDeviceMapModel).where(
            IotDeviceMapModel.room_id == room_id,
            IotDeviceMapModel.is_active.is_(True),
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_all_active(self) -> list[IotDeviceMap]:
        stmt = select(IotDeviceMapModel).where(IotDeviceMapModel.is_active.is_(True))
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]
