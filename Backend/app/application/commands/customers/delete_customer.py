"""Delete customer command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError


@dataclass
class DeleteCustomerCommand:
    customer_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class DeleteCustomerHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: DeleteCustomerCommand):
        customer = await self.uow.customers.get(cmd.customer_id)
        if not customer:
            raise NotFoundError("Customer", cmd.customer_id)

        await self.uow.customers.delete(cmd.customer_id)
        await AuditLogger(self.uow).log(
            action="DELETE_CUSTOMER",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="customer", target_id=cmd.customer_id,
            description=f"Xóa khách thuê '{customer.full_name}'",
        )
        await self.uow.commit()
