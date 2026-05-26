from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.room_image import RoomImage as RoomImageEntity
from app.domain.repositories.room_image_repository import IRoomImageRepository
from app.infrastructure.database.models.room_image import RoomImage as RoomImageModel


class SqlAlchemyRoomImageRepository(IRoomImageRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_entity(m: RoomImageModel) -> RoomImageEntity:
        return RoomImageEntity(
            id=m.image_id,
            room_id=m.room_id,
            file_name=m.file_name,
            file_path=m.file_path,
            is_primary=bool(m.is_primary),
            created_date=m.created_date,
        )

    async def list_by_room(self, room_id: int) -> list[RoomImageEntity]:
        stmt = (
            select(RoomImageModel)
            .where(RoomImageModel.room_id == room_id)
            .order_by(RoomImageModel.is_primary.desc(), RoomImageModel.created_date.asc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_entity(r) for r in rows]

    async def list_by_rooms(self, room_ids: list[int]) -> list[RoomImageEntity]:
        if not room_ids:
            return []
        stmt = (
            select(RoomImageModel)
            .where(RoomImageModel.room_id.in_(room_ids))
            .order_by(
                RoomImageModel.room_id,
                RoomImageModel.is_primary.desc(),
                RoomImageModel.created_date.asc(),
            )
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_entity(r) for r in rows]

    async def get(self, image_id: int) -> RoomImageEntity | None:
        m = await self._session.get(RoomImageModel, image_id)
        return self._to_entity(m) if m else None

    async def add(self, image: RoomImageEntity) -> RoomImageEntity:
        m = RoomImageModel(
            room_id=image.room_id,
            file_name=image.file_name,
            file_path=image.file_path,
            is_primary=bool(image.is_primary),
        )
        if image.is_primary:
            # Unset any other primary in this room
            others = (await self._session.execute(
                select(RoomImageModel).where(RoomImageModel.room_id == image.room_id)
            )).scalars().all()
            for o in others:
                o.is_primary = False
        self._session.add(m)
        await self._session.flush()
        return self._to_entity(m)

    async def delete(self, image_id: int) -> bool:
        m = await self._session.get(RoomImageModel, image_id)
        if m is None:
            return False
        was_primary = bool(m.is_primary)
        room_id = m.room_id
        await self._session.delete(m)
        await self._session.flush()
        if was_primary:
            await self._promote_oldest_primary(room_id)
        return True

    async def set_primary(self, room_id: int, image_id: int) -> None:
        stmt = select(RoomImageModel).where(RoomImageModel.room_id == room_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        found = False
        for r in rows:
            if r.image_id == image_id:
                r.is_primary = True
                found = True
            else:
                r.is_primary = False
        if not found:
            raise KeyError(f"image_id={image_id} not found in room_id={room_id}")
        await self._session.flush()

    async def clear_primary_if_deleted(self, room_id: int) -> None:
        # Promote oldest image to primary if no image in the room is primary.
        await self._promote_oldest_primary(room_id)

    async def _promote_oldest_primary(self, room_id: int) -> None:
        stmt = (
            select(RoomImageModel)
            .where(RoomImageModel.room_id == room_id)
            .order_by(RoomImageModel.is_primary.desc(), RoomImageModel.created_date.asc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        if not rows:
            return
        if any(r.is_primary for r in rows):
            return
        rows[0].is_primary = True
        await self._session.flush()
