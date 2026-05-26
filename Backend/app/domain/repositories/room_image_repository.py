from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.entities.room_image import RoomImage


class IRoomImageRepository(ABC):
    @abstractmethod
    async def list_by_room(self, room_id: int) -> list[RoomImage]: ...

    @abstractmethod
    async def list_by_rooms(self, room_ids: list[int]) -> list[RoomImage]: ...

    @abstractmethod
    async def get(self, image_id: int) -> RoomImage | None: ...

    @abstractmethod
    async def add(self, image: RoomImage) -> RoomImage: ...

    @abstractmethod
    async def delete(self, image_id: int) -> bool: ...

    @abstractmethod
    async def set_primary(self, room_id: int, image_id: int) -> None:
        """Mark one image as primary and unset all others in the same room."""

    @abstractmethod
    async def clear_primary_if_deleted(self, room_id: int) -> None:
        """If no image in the room is primary, mark the oldest one primary."""
