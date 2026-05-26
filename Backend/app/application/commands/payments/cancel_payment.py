"""Cancel payment command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.payment import Payment
from app.domain.exceptions import NotFoundError


@dataclass
class CancelPaymentCommand:
    payment_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CancelPaymentHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CancelPaymentCommand) -> Payment:
        payment = await self.uow.payments.get(cmd.payment_id)
        if not payment:
            raise NotFoundError("Payment", cmd.payment_id)

        payment.cancel()
        await self.uow.payments.update(payment)
        await AuditLogger(self.uow).log(
            action="CANCEL_PAYMENT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="payment", target_id=payment.payment_id,
            description=f"Hủy phiếu thu #{payment.payment_id}",
        )
        await self.uow.commit()
        return payment
