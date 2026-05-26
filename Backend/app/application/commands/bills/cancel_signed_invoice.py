"""Cancel signed invoice command + handler (ND123 Article 19 — hủy hóa đơn)."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class CancelSignedInvoiceCommand:
    bill_id: int
    reason: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CancelSignedInvoiceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CancelSignedInvoiceCommand) -> Bill:
        bill = await self.uow.bills.get(cmd.bill_id)
        if not bill:
            raise NotFoundError("Bill", cmd.bill_id)
        if not bill.is_signed():
            raise DomainError("Chỉ hóa đơn đã ký số mới có thể hủy")

        bill.cancel_signature()
        saved = await self.uow.bills.update(bill)

        reason = (cmd.reason or "").strip() or "không nêu lý do"
        await AuditLogger(self.uow).log(
            action="CANCEL_INVOICE_SIGNATURE",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="bill", target_id=saved.bill_id,
            description=f"Hủy chữ ký hóa đơn #{saved.bill_id} — lý do: {reason}",
        )
        await self.uow.commit()
        return saved
