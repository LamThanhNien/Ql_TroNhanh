"""Confirm payment command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.payment import Payment
from app.domain.exceptions import NotFoundError


@dataclass
class ConfirmPaymentCommand:
    payment_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class ConfirmPaymentHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: ConfirmPaymentCommand) -> Payment:
        payment = await self.uow.payments.get(cmd.payment_id)
        if not payment:
            raise NotFoundError("Payment", cmd.payment_id)

        payment.confirm()
        await self.uow.payments.update(payment)

        # Check if bill is fully paid
        total_paid = await self.uow.payments.sum_paid_for_bill(payment.bill_id)
        bill = await self.uow.bills.get(payment.bill_id)
        if bill:
            bill.check_fully_paid(total_paid)
            await self.uow.bills.update(bill)

        await AuditLogger(self.uow).log(
            action="CONFIRM_PAYMENT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="payment", target_id=payment.payment_id,
            description=f"Xác nhận thanh toán #{payment.payment_id} cho HĐ #{payment.bill_id}: {payment.amount_paid:,.0f}đ",
        )
        await self.uow.commit()
        return payment
