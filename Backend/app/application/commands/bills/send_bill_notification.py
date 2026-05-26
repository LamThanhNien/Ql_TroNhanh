"""Send bill notification command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError
from app.infrastructure.notifications.db_notifier import DbNotifier


@dataclass
class SendBillNotificationCommand:
    bill_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class SendBillNotificationHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: SendBillNotificationCommand):
        bill = await self.uow.bills.get(cmd.bill_id)
        if not bill:
            raise NotFoundError("Bill", cmd.bill_id)

        contract = await self.uow.contracts.get(bill.contract_id)
        if not contract:
            raise NotFoundError("Contract", bill.contract_id)

        customer = await self.uow.customers.get(contract.customer_id)
        if not customer or not customer.account_id:
            return

        notifier = DbNotifier(self.uow)
        await notifier.notify_tenant_bill(
            account_id=customer.account_id,
            month=bill.month,
            year=bill.year,
            total=bill.total_amount,
            bill_id=bill.bill_id,
        )
        await AuditLogger(self.uow).log(
            action="SEND_BILL_NOTIFICATION",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="bill", target_id=cmd.bill_id,
            description=f"Gửi thông báo hóa đơn #{cmd.bill_id} đến tenant",
        )
        await self.uow.commit()
