"""Update customer command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.customer import Customer
from app.domain.exceptions import NotFoundError


@dataclass
class UpdateCustomerCommand:
    customer_id: int
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    address: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateCustomerHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateCustomerCommand) -> Customer:
        customer = await self.uow.customers.get(cmd.customer_id)
        if not customer:
            raise NotFoundError("Customer", cmd.customer_id)

        if cmd.full_name is not None:
            customer.full_name = cmd.full_name
        if cmd.phone is not None:
            customer.phone = cmd.phone
        if cmd.email is not None:
            customer.email = cmd.email
        if cmd.cccd is not None:
            customer.cccd = cmd.cccd
        if cmd.date_of_birth is not None:
            customer.date_of_birth = cmd.date_of_birth
        if cmd.gender is not None:
            customer.gender = cmd.gender
        if cmd.place_of_origin is not None:
            customer.place_of_origin = cmd.place_of_origin

        resolved_permanent_address = (
            cmd.permanent_address if cmd.permanent_address is not None else cmd.address
        )
        if resolved_permanent_address is not None:
            customer.address = resolved_permanent_address
            customer.permanent_address = resolved_permanent_address

        saved = await self.uow.customers.update(customer)
        await AuditLogger(self.uow).log(
            action="UPDATE_CUSTOMER",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="customer", target_id=saved.customer_id,
            description=f"Cập nhật khách thuê '{saved.full_name}'",
        )
        await self.uow.commit()
        return saved
