"""Delete bill command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class DeleteBillCommand:
    bill_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class DeleteBillHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: DeleteBillCommand):
        bill = await self.uow.bills.get(cmd.bill_id)
        if not bill:
            raise NotFoundError("Bill", cmd.bill_id)
        if bill.paid == Bill.PAID:
            raise DomainError("Hóa đơn đã thanh toán, không thể xóa")
        if bill.is_signed():
            raise DomainError(
                "Hóa đơn đã ký số, không thể xóa. "
                "Vui lòng hủy chữ ký rồi tạo hóa đơn thay thế."
            )
        await self.uow.bills.delete(cmd.bill_id)
        await AuditLogger(self.uow).log(
            action="DELETE_BILL",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="bill", target_id=cmd.bill_id,
            description=f"Xóa hóa đơn #{cmd.bill_id}",
        )
        await self.uow.commit()
