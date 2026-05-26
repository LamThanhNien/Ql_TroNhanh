"""SQLAlchemy implementation of IRoomRepository — tenant-scoped."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select, func as sa_func

from app.domain.entities.room import Room as RoomEntity
from app.domain.repositories.room_repository import IRoomRepository
from app.infrastructure.database.models.room import Room
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyRoomRepository(
    TenantScopedSqlAlchemyRepository[RoomEntity], IRoomRepository
):
    model_class = Room
    pk_field = "room_id"

    def _to_entity(self, model: Room) -> RoomEntity:
        return RoomEntity(
            room_id=model.room_id,
            landlord_account_id=model.landlord_account_id,
            room_number=model.room_number,
            price=model.price,
            status=model.status,
            area=model.area,
            address=model.address,
            description=model.description,
            created_date=model.created_date,
            updated_date=model.updated_date,
        )

    def _to_model(self, entity: RoomEntity) -> Room:
        return Room(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            room_number=entity.room_number,
            price=entity.price,
            status=entity.status,
            area=entity.area,
            address=entity.address,
            description=entity.description,
        )

    def _update_model(self, model: Room, entity: RoomEntity):
        model.room_number = entity.room_number
        model.price = entity.price
        model.status = entity.status
        model.area = entity.area
        if entity.address is not None:
            model.address = entity.address
        model.description = entity.description

    async def list(
        self,
        filters: dict[str, Any] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[RoomEntity], int]:
        stmt = select(Room)
        count_stmt = select(sa_func.count()).select_from(Room)
        stmt = self._apply_tenant_filter(stmt)
        count_stmt = self._apply_tenant_filter(count_stmt)

        if filters:
            if filters.get("status") is not None:
                stmt = stmt.where(Room.status == filters["status"])
                count_stmt = count_stmt.where(Room.status == filters["status"])
            if filters.get("search"):
                pattern = f"%{filters['search']}%"
                stmt = stmt.where(Room.room_number.ilike(pattern))
                count_stmt = count_stmt.where(Room.room_number.ilike(pattern))
            if filters.get("min_price") is not None:
                stmt = stmt.where(Room.price >= filters["min_price"])
                count_stmt = count_stmt.where(Room.price >= filters["min_price"])
            if filters.get("max_price") is not None:
                stmt = stmt.where(Room.price <= filters["max_price"])
                count_stmt = count_stmt.where(Room.price <= filters["max_price"])

        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar() or 0

        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()], total

    async def list_all(self):
        stmt = select(Room).order_by(Room.room_number)
        stmt = self._apply_tenant_filter(stmt)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [self._to_entity(m) for m in rows]

    async def find_available(self) -> list[RoomEntity]:
        stmt = select(Room).where(Room.status == 0)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def find_by_number(self, room_number: str) -> RoomEntity | None:
        stmt = select(Room).where(Room.room_number == room_number)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def count_by_status(self) -> dict[int, int]:
        stmt = select(Room.status, sa_func.count(Room.room_id)).group_by(Room.status)
        stmt = self._apply_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return {row[0]: row[1] for row in result.all()}
