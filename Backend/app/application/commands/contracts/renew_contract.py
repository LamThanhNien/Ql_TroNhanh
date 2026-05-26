"""Renew contract command + handler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract
from app.domain.exceptions import NotFoundError


@dataclass
class RenewContractCommand:
    contract_id: int
    new_end_date: str
    new_price: float | None = None
    note: str | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class RenewContractHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: RenewContractCommand) -> Contract:
        contract = await self.uow.contracts.get(cmd.contract_id)
        if not contract:
            raise NotFoundError("Contract", cmd.contract_id)

        new_price = contract.renew(date.fromisoformat(cmd.new_end_date), cmd.new_price)

        if cmd.note:
            contract.note = cmd.note

        contract.version += 1
        contract.content_hash = contract.compute_content_hash()

        if new_price is not None:
            room = await self.uow.rooms.get(contract.room_id)
            if room:
                room.price = new_price
                await self.uow.rooms.update(room)

        saved = await self.uow.contracts.update(contract)
        await AuditLogger(self.uow).log(
            action="RENEW_CONTRACT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="contract", target_id=saved.contract_id,
            description=f"Gia hạn hợp đồng #{saved.contract_id} đến {cmd.new_end_date} (v{saved.version})",
        )
        await self.uow.commit()
        return saved
