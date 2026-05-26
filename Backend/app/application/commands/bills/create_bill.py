"""Create bill command + handler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill
from app.domain.exceptions import NotFoundError


@dataclass
class CreateBillCommand:
    contract_id: int
    month: int
    year: int
    total_amount: float
    due_date: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreateBillHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateBillCommand) -> Bill:
        contract = await self.uow.contracts.get(cmd.contract_id)
        if not contract:
            raise NotFoundError("Contract", cmd.contract_id)

        bill = Bill(
            bill_id=None,
            contract_id=cmd.contract_id,
            month=cmd.month,
            year=cmd.year,
            total_amount=cmd.total_amount,
            due_date=date.fromisoformat(cmd.due_date) if cmd.due_date else None,
        )
        saved = await self.uow.bills.add(bill)
        await AuditLogger(self.uow).log(
            action="CREATE_BILL",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="bill", target_id=saved.bill_id,
            description=f"Tạo hóa đơn HĐ #{cmd.contract_id} kỳ {cmd.month:02d}/{cmd.year}: {cmd.total_amount:,.0f}đ",
        )
        await self.uow.commit()
        return saved
