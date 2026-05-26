"""Create contract command + handler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class CreateContractCommand:
    customer_id: int
    room_id: int
    start_date: str
    end_date: str
    deposit: float = 0
    note: str | None = None
    tax_mode: str = "LANDLORD_BEARS"
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreateContractHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateContractCommand) -> Contract:
        room = await self.uow.rooms.get(cmd.room_id)
        if not room:
            raise NotFoundError("Room", cmd.room_id)
        if not room.is_available():
            raise DomainError("Phòng không khả dụng")

        customer = await self.uow.customers.get(cmd.customer_id)
        if not customer:
            raise NotFoundError("Customer", cmd.customer_id)

        existing = await self.uow.contracts.find_active_by_customer(cmd.customer_id)
        if existing:
            raise DomainError("Khách đã có hợp đồng đang hoạt động")

        contract = Contract(
            contract_id=None,
            customer_id=cmd.customer_id,
            room_id=cmd.room_id,
            start_date=date.fromisoformat(cmd.start_date),
            end_date=date.fromisoformat(cmd.end_date),
            deposit=cmd.deposit,
            status=Contract.STATUS_DRAFT,
            note=cmd.note,
            tax_mode=cmd.tax_mode or "LANDLORD_BEARS",
        )

        saved = await self.uow.contracts.add(contract)
        await AuditLogger(self.uow).log(
            action="CREATE_CONTRACT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="contract", target_id=saved.contract_id,
            description=f"Tạo hợp đồng phòng #{cmd.room_id}, khách #{cmd.customer_id}",
        )
        await self.uow.commit()
        return saved
