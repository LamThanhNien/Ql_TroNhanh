"""Commands for assigning/unassigning IoT devices to rooms."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.iot_device_map import IotDeviceMap
from app.domain.exceptions import ConflictError, NotFoundError


@dataclass
class AssignDeviceCommand:
    device_id: str
    room_id: int
    label: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class AssignDeviceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: AssignDeviceCommand) -> IotDeviceMap:
        existing = await self.uow.iot_device_maps.find_by_device_id(cmd.device_id)
        if existing and existing.is_active:
            raise ConflictError(f"Thiết bị {cmd.device_id} đã được gán cho phòng khác")

        room = await self.uow.rooms.get(cmd.room_id)
        if not room:
            raise NotFoundError("Room", cmd.room_id)

        # Derive landlord from the room — admin can assign directly without
        # impersonate; landlord/impersonating admin will match their scope.
        landlord_id = getattr(room, "landlord_account_id", None)

        if existing:
            existing.room_id = cmd.room_id
            existing.label = cmd.label
            existing.is_active = True
            if landlord_id is not None:
                existing.landlord_account_id = landlord_id
            saved = await self.uow.iot_device_maps.update(existing)
        else:
            entity = IotDeviceMap(
                id=None,
                device_id=cmd.device_id,
                room_id=cmd.room_id,
                landlord_account_id=landlord_id,
                label=cmd.label,
                is_active=True,
            )
            saved = await self.uow.iot_device_maps.add(entity)

        await AuditLogger(self.uow).log(
            action="ASSIGN_IOT_DEVICE",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="iot_device_map", target_id=saved.id,
            description=f"Gán thiết bị {cmd.device_id} cho phòng #{cmd.room_id}",
        )
        await self.uow.commit()
        return saved


@dataclass
class UnassignDeviceCommand:
    device_id: str
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UnassignDeviceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UnassignDeviceCommand):
        mapping = await self.uow.iot_device_maps.find_by_device_id(cmd.device_id)
        if not mapping:
            raise NotFoundError("IotDeviceMap", cmd.device_id)
        mapping.is_active = False
        await self.uow.iot_device_maps.update(mapping)
        await AuditLogger(self.uow).log(
            action="UNASSIGN_IOT_DEVICE",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="iot_device_map", target_id=mapping.id,
            description=f"Hủy gán thiết bị {cmd.device_id}",
        )
        await self.uow.commit()
