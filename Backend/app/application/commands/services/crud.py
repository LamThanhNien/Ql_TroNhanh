"""Service CRUD commands + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.service import Service
from app.domain.exceptions import NotFoundError


@dataclass
class CreateServiceCommand:
    service_name: str
    unit_price: float
    unit: str | None = None
    description: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreateServiceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateServiceCommand) -> Service:
        svc = Service(
            service_id=None,
            service_name=cmd.service_name,
            unit_price=cmd.unit_price,
            unit=cmd.unit,
            description=cmd.description,
        )
        saved = await self.uow.services.add(svc)
        await AuditLogger(self.uow).log(
            action="CREATE_SERVICE",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="service", target_id=saved.service_id,
            description=f"Tạo dịch vụ '{saved.service_name}': {saved.unit_price:,.0f}đ/{saved.unit or ''}",
        )
        await self.uow.commit()
        return saved


@dataclass
class UpdateServiceCommand:
    service_id: int
    service_name: str | None = None
    unit_price: float | None = None
    unit: str | None = None
    description: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateServiceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateServiceCommand) -> Service:
        svc = await self.uow.services.get(cmd.service_id)
        if not svc:
            raise NotFoundError("Service", cmd.service_id)
        if cmd.service_name is not None:
            svc.service_name = cmd.service_name
        if cmd.unit_price is not None:
            svc.unit_price = cmd.unit_price
        if cmd.unit is not None:
            svc.unit = cmd.unit
        if cmd.description is not None:
            svc.description = cmd.description
        saved = await self.uow.services.update(svc)
        await AuditLogger(self.uow).log(
            action="UPDATE_SERVICE",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="service", target_id=saved.service_id,
            description=f"Cập nhật dịch vụ '{saved.service_name}'",
        )
        await self.uow.commit()
        return saved


@dataclass
class DeleteServiceCommand:
    service_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class DeleteServiceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: DeleteServiceCommand):
        svc = await self.uow.services.get(cmd.service_id)
        if not svc:
            raise NotFoundError("Service", cmd.service_id)
        await self.uow.services.delete(cmd.service_id)
        await AuditLogger(self.uow).log(
            action="DELETE_SERVICE",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="service", target_id=cmd.service_id,
            description=f"Xóa dịch vụ '{svc.service_name}'",
        )
        await self.uow.commit()
