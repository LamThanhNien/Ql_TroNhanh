"""Maintenance request commands + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.request import MaintenanceRequest
from app.domain.exceptions import NotFoundError


@dataclass
class CreateRequestCommand:
    customer_id: int
    room_id: int
    content: str
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreateRequestHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateRequestCommand) -> MaintenanceRequest:
        req = MaintenanceRequest(
            request_id=None,
            customer_id=cmd.customer_id,
            room_id=cmd.room_id,
            content=cmd.content,
        )
        saved = await self.uow.requests.add(req)
        await AuditLogger(self.uow).log(
            action="CREATE_REQUEST",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="request", target_id=saved.request_id,
            description=f"Gửi yêu cầu từ phòng #{cmd.room_id}, khách #{cmd.customer_id}",
        )
        await self.uow.commit()
        return saved


@dataclass
class UpdateRequestStatusCommand:
    request_id: int
    status: int
    response: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateRequestStatusHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateRequestStatusCommand) -> MaintenanceRequest:
        req = await self.uow.requests.get(cmd.request_id)
        if not req:
            raise NotFoundError("Request", cmd.request_id)
        req.update_status(cmd.status, cmd.response)
        saved = await self.uow.requests.update(req)
        await AuditLogger(self.uow).log(
            action="UPDATE_REQUEST",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="request", target_id=saved.request_id,
            description=f"Cập nhật yêu cầu #{saved.request_id} → trạng thái {cmd.status}",
        )
        await self.uow.commit()
        return saved
