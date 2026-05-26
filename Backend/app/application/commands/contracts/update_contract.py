"""Update contract command + handler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract
from app.domain.exceptions import NotFoundError, DomainError


@dataclass
class UpdateContractCommand:
    contract_id: int
    start_date: str | None = None
    end_date: str | None = None
    deposit: float | None = None
    note: str | None = None
    tax_mode: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class UpdateContractHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateContractCommand) -> Contract:
        contract = await self.uow.contracts.get(cmd.contract_id)
        if not contract:
            raise NotFoundError("Contract", cmd.contract_id)

        if contract.status != Contract.STATUS_DRAFT:
            raise DomainError("Hợp đồng đã ký, không thể sửa nội dung. Vui lòng tạo hợp đồng mới hoặc gia hạn.")

        if cmd.start_date is not None:
            contract.start_date = date.fromisoformat(cmd.start_date)
        if cmd.end_date is not None:
            contract.end_date = date.fromisoformat(cmd.end_date)
        if cmd.deposit is not None:
            contract.deposit = cmd.deposit
        if cmd.note is not None:
            contract.note = cmd.note
        if cmd.tax_mode is not None:
            contract.tax_mode = cmd.tax_mode

        saved = await self.uow.contracts.update(contract)
        await AuditLogger(self.uow).log(
            action="UPDATE_CONTRACT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="contract", target_id=saved.contract_id,
            description=f"Cập nhật hợp đồng #{saved.contract_id}",
        )
        await self.uow.commit()
        return saved
