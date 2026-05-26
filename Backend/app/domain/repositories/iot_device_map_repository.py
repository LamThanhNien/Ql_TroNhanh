"""Repository interface for IoT device-room mappings."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.iot_device_map import IotDeviceMap
from app.domain.repositories.base import IRepository


class IIotDeviceMapRepository(IRepository[IotDeviceMap]):
    @abstractmethod
    async def find_by_device_id(self, device_id: str) -> IotDeviceMap | None: ...

    @abstractmethod
    async def find_by_room_id(self, room_id: int) -> list[IotDeviceMap]: ...

    @abstractmethod
    async def find_all_active(self) -> list[IotDeviceMap]: ...
