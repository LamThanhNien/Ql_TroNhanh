"""SQLAlchemy implementation of IUtilityReadingRepository — tenant-scoped."""

from __future__ import annotations

from sqlalchemy import select, func as sa_func

from app.domain.entities.utility_reading import UtilityReading as UREntity
from app.domain.repositories.utility_reading_repository import IUtilityReadingRepository
from app.infrastructure.database.models.so_dien_nuoc import SoDienNuoc
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyUtilityReadingRepository(
    TenantScopedSqlAlchemyRepository[UREntity], IUtilityReadingRepository
):
    model_class = SoDienNuoc
    pk_field = "id"

    def _to_entity(self, model: SoDienNuoc) -> UREntity:
        return UREntity(
            id=model.id,
            landlord_account_id=model.landlord_account_id,
            room_id=model.room_id,
            month=model.month,
            year=model.year,
            electric_start=model.electric_start,
            electric_end=model.electric_end,
            water_start=model.water_start,
            water_end=model.water_end,
            source=getattr(model, "source", "MANUAL") or "MANUAL",
            confirmation_status=getattr(model, "confirmation_status", "CONFIRMED") or "CONFIRMED",
            confirmed_at=getattr(model, "confirmed_at", None),
            created_date=model.created_date,
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: UREntity) -> SoDienNuoc:
        return SoDienNuoc(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            room_id=entity.room_id,
            month=entity.month,
            year=entity.year,
            electric_start=entity.electric_start,
            electric_end=entity.electric_end,
            water_start=entity.water_start,
            water_end=entity.water_end,
            source=entity.source,
            confirmation_status=entity.confirmation_status,
            confirmed_at=entity.confirmed_at,
        )

    def _update_model(self, model: SoDienNuoc, entity: UREntity):
        model.room_id = entity.room_id
        model.month = entity.month
        model.year = entity.year
        model.electric_start = entity.electric_start
        model.electric_end = entity.electric_end
        model.water_start = entity.water_start
        model.water_end = entity.water_end
        model.source = entity.source
        model.confirmation_status = entity.confirmation_status
        model.confirmed_at = entity.confirmed_at

    async def find_by_room_month(self, room_id: int, month: int, year: int) -> UREntity | None:
        stmt = select(SoDienNuoc).where(
            SoDienNuoc.room_id == room_id,
            SoDienNuoc.month == month,
            SoDienNuoc.year == year,
        )
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def list_for_year_export(self, year: int):
        from app.domain.repositories.utility_reading_repository import UtilityReadingExportRow
        from app.infrastructure.database.models.room import Room as RoomModel
        stmt = (
            select(SoDienNuoc, RoomModel)
            .outerjoin(RoomModel, SoDienNuoc.room_id == RoomModel.room_id)
            .where(SoDienNuoc.year == year)
            .order_by(RoomModel.room_number, SoDienNuoc.month)
        )
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).all()
        return [
            UtilityReadingExportRow(
                reading_id=r.id,
                room_id=r.room_id,
                room_number=(room.room_number if room else None),
                year=int(r.year),
                month=int(r.month),
                electric_start=float(r.electric_start or 0),
                electric_end=float(r.electric_end or 0),
                water_start=float(r.water_start or 0),
                water_end=float(r.water_end or 0),
            )
            for r, room in rows
        ]

    async def sum_usage_by_month(self, year: int, month: int) -> tuple[float, float]:
        stmt = select(
            sa_func.coalesce(
                sa_func.sum(SoDienNuoc.electric_end - SoDienNuoc.electric_start), 0
            ),
            sa_func.coalesce(
                sa_func.sum(SoDienNuoc.water_end - SoDienNuoc.water_start), 0
            ),
        ).where(SoDienNuoc.year == year, SoDienNuoc.month == month)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        row = result.one()
        return float(row[0]), float(row[1])

    async def list_by_room(self, room_id: int) -> list[UREntity]:
        stmt = select(SoDienNuoc).where(
            SoDienNuoc.room_id == room_id,
        ).order_by(SoDienNuoc.year.desc(), SoDienNuoc.month.desc())
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]
