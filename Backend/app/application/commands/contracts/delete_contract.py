"""Delete contract command + handler — removes non-active contract records."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class DeleteContractCommand:
    contract_id: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class DeleteContractHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: DeleteContractCommand) -> None:
        contract = await self.uow.contracts.get(cmd.contract_id)
        if not contract:
            raise NotFoundError("Contract", cmd.contract_id)

        if contract.status == Contract.STATUS_ACTIVE:
            raise DomainError("Không thể xóa hợp đồng đang hoạt động. Vui lòng kết thúc hoặc hủy trước.")

        await self.uow.contracts.delete(cmd.contract_id)
        await AuditLogger(self.uow).log(
            action="DELETE_CONTRACT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="contract", target_id=cmd.contract_id,
            description=f"Xóa hợp đồng #{cmd.contract_id}",
        )
        await self.uow.commit()
