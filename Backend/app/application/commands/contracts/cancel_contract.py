"""Cancel contract command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract
from app.domain.exceptions import NotFoundError


@dataclass
class CancelContractCommand:
    contract_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CancelContractHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CancelContractCommand) -> Contract:
        contract = await self.uow.contracts.get(cmd.contract_id)
        if not contract:
            raise NotFoundError("Contract", cmd.contract_id)

        was_active = contract.status == Contract.STATUS_ACTIVE
        contract.cancel()

        if was_active:
            room = await self.uow.rooms.get(contract.room_id)
            if room and room.status == room.STATUS_RENTED:
                room.mark_empty()
                await self.uow.rooms.update(room)

        saved = await self.uow.contracts.update(contract)
        await AuditLogger(self.uow).log(
            action="CANCEL_CONTRACT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="contract", target_id=saved.contract_id,
            description=f"Hủy hợp đồng #{saved.contract_id}",
        )
        await self.uow.commit()
        return saved
