"""Admin command: reset landlord password to a fresh temp value."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.commands.admin.create_landlord import _generate_temp_password
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import DomainError, NotFoundError
from app.domain.value_objects.tenant_scope import ROLE_LANDLORD
from app.utils.security import hash_password


@dataclass
class ResetLandlordPasswordCommand:
    landlord_account_id: int
    actor_id: int | None
    actor_username: str | None
    actor_ip: str | None


@dataclass
class ResetLandlordPasswordResult:
    temp_password: str


class ResetLandlordPasswordHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: ResetLandlordPasswordCommand) -> ResetLandlordPasswordResult:
        account = await self.uow.accounts.get(cmd.landlord_account_id)
        if account is None:
            raise NotFoundError("Account", cmd.landlord_account_id)
        if account.role != ROLE_LANDLORD:
            raise DomainError("Tài khoản không phải là chủ trọ")

        temp_pw = _generate_temp_password()
        account.password = hash_password(temp_pw)
        account.must_change_password = 1
        await self.uow.accounts.update(account)

        await AuditLogger(self.uow).log(
            action="ADMIN_RESET_LANDLORD_PASSWORD",
            actor_id=cmd.actor_id,
            actor_username=cmd.actor_username,
            actor_ip=cmd.actor_ip,
            target_type="account",
            target_id=cmd.landlord_account_id,
            description=f"Reset mật khẩu chủ trọ {account.username}",
        )
        await self.uow.commit()

        return ResetLandlordPasswordResult(temp_password=temp_pw)
