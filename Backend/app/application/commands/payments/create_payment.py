"""Create payment command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.payment import Payment
from app.domain.exceptions import NotFoundError


@dataclass
class CreatePaymentCommand:
    bill_id: int
    amount_paid: float
    payment_method: str | None = None
    transaction_ref: str | None = None
    note: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreatePaymentHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreatePaymentCommand) -> Payment:
        bill = await self.uow.bills.get(cmd.bill_id)
        if not bill:
            raise NotFoundError("Bill", cmd.bill_id)

        payment = Payment(
            payment_id=None,
            bill_id=cmd.bill_id,
            amount_paid=cmd.amount_paid,
            payment_method=cmd.payment_method,
            transaction_ref=cmd.transaction_ref,
            note=cmd.note,
        )
        saved = await self.uow.payments.add(payment)
        await AuditLogger(self.uow).log(
            action="CREATE_PAYMENT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="payment", target_id=saved.payment_id,
            description=f"Tạo phiếu thu cho HĐ #{cmd.bill_id}: {cmd.amount_paid:,.0f}đ ({cmd.payment_method or 'CASH'})",
        )
        await self.uow.commit()
        return saved
