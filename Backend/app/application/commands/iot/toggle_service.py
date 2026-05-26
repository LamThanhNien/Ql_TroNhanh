"""Toggle IoT service_enabled on a device-room mapping."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.iot_device_map import IotDeviceMap
from app.domain.exceptions import NotFoundError


@dataclass
class ToggleServiceCommand:
    device_id: str
    enabled: bool
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class ToggleServiceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: ToggleServiceCommand) -> IotDeviceMap:
        mapping = await self.uow.iot_device_maps.find_by_device_id(cmd.device_id)
        if not mapping:
            raise NotFoundError("IotDeviceMap", cmd.device_id)
        mapping.service_enabled = cmd.enabled
        saved = await self.uow.iot_device_maps.update(mapping)
        await AuditLogger(self.uow).log(
            action="TOGGLE_IOT_SERVICE",
            actor_id=cmd.actor_id,
            actor_username=cmd.actor_username,
            actor_ip=cmd.actor_ip,
            target_type="iot_device_map",
            target_id=saved.id,
            description=f"{'Bật' if cmd.enabled else 'Tắt'} dịch vụ IoT cho {cmd.device_id}",
        )
        await self.uow.commit()
        return saved
