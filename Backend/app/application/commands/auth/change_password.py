"""Change password command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import DomainError, NotFoundError
from app.utils.security import verify_password, hash_password


@dataclass
class ChangePasswordCommand:
    account_id: int
    old_password: str
    new_password: str
    actor_ip: str | None = None


class ChangePasswordHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: ChangePasswordCommand):
        account = await self.uow.accounts.get(cmd.account_id)
        if not account:
            raise NotFoundError("Account", cmd.account_id)

        if not verify_password(cmd.old_password, account.password):
            raise DomainError("Mật khẩu cũ không đúng")

        account.password = hash_password(cmd.new_password)
        account.must_change_password = 0
        await self.uow.accounts.update(account)
        await AuditLogger(self.uow).log(
            action="CHANGE_PASSWORD",
            actor_id=account.account_id,
            actor_username=account.username,
            actor_ip=cmd.actor_ip,
            target_type="account",
            target_id=account.account_id,
            description="Đổi mật khẩu thành công",
        )
        await self.uow.commit()
