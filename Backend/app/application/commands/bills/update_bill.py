"""Update bill command + handler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class UpdateBillCommand:
    bill_id: int
    total_amount: float | None = None
    due_date: str | None = None
    paid: int | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateBillHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateBillCommand) -> Bill:
        bill = await self.uow.bills.get(cmd.bill_id)
        if not bill:
            raise NotFoundError("Bill", cmd.bill_id)

        if bill.is_signed() and (cmd.total_amount is not None or cmd.due_date is not None):
            raise DomainError(
                "Hóa đơn đã ký số, không thể sửa nội dung. "
                "Chỉ có thể cập nhật trạng thái thanh toán."
            )
        if bill.paid == Bill.PAID and (cmd.total_amount is not None or cmd.due_date is not None):
            raise DomainError("Hóa đơn đã thanh toán, không thể chỉnh sửa số tiền hoặc hạn thanh toán")

        if cmd.total_amount is not None:
            bill.total_amount = cmd.total_amount
        if cmd.due_date is not None:
            bill.due_date = date.fromisoformat(cmd.due_date)
        if cmd.paid is not None:
            bill.paid = cmd.paid

        saved = await self.uow.bills.update(bill)
        await AuditLogger(self.uow).log(
            action="UPDATE_BILL",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="bill", target_id=saved.bill_id,
            description=f"Cập nhật hóa đơn #{saved.bill_id}",
        )
        await self.uow.commit()
        return saved
