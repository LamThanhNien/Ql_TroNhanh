"""Admin command: lock or unlock a landlord account."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import DomainError, NotFoundError
from app.domain.value_objects.tenant_scope import ROLE_LANDLORD


@dataclass
class LockLandlordCommand:
    landlord_account_id: int
    locked: bool
    reason: str | None
    actor_id: int | None
    actor_username: str | None
    actor_ip: str | None


class LockLandlordHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: LockLandlordCommand) -> None:
        account = await self.uow.accounts.get(cmd.landlord_account_id)
        if account is None:
            raise NotFoundError("Account", cmd.landlord_account_id)
        if account.role != ROLE_LANDLORD:
            raise DomainError("Tài khoản không phải là chủ trọ")

        account.status = 0 if cmd.locked else 1
        await self.uow.accounts.update(account)

        await AuditLogger(self.uow).log(
            action="ADMIN_LOCK_LANDLORD" if cmd.locked else "ADMIN_UNLOCK_LANDLORD",
            actor_id=cmd.actor_id,
            actor_username=cmd.actor_username,
            actor_ip=cmd.actor_ip,
            target_type="account",
            target_id=cmd.landlord_account_id,
            description=(cmd.reason or ("Khoá tài khoản" if cmd.locked else "Mở khoá tài khoản")),
        )
        await self.uow.commit()
