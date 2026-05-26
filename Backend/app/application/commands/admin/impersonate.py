"""Admin command: issue a JWT that carries impersonate claims.

The new token has the admin's account_id as `sub` but a separate
`impersonate_landlord_id`. The TenantContext middleware (in dependencies.py)
will read the claim and scope queries to that landlord.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import DomainError, NotFoundError
from app.domain.value_objects.tenant_scope import ROLE_ADMIN, ROLE_LANDLORD
from app.utils.security import create_access_token


@dataclass
class ImpersonateCommand:
    admin_account_id: int
    admin_username: str
    target_landlord_id: int
    actor_ip: str | None


@dataclass
class ImpersonateResult:
    access_token: str
    impersonate_session_id: str


class ImpersonateHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: ImpersonateCommand) -> ImpersonateResult:
        admin = await self.uow.accounts.get(cmd.admin_account_id)
        if admin is None or admin.role != ROLE_ADMIN:
            raise DomainError("Chỉ admin mới có thể impersonate")

        landlord = await self.uow.accounts.get(cmd.target_landlord_id)
        if landlord is None:
            raise NotFoundError("Landlord", cmd.target_landlord_id)
        if landlord.role != ROLE_LANDLORD:
            raise DomainError("Đối tượng impersonate phải là chủ trọ")
        if landlord.status == 0:
            raise DomainError("Không thể impersonate chủ trọ đã bị khoá")

        session_id = f"imp_{secrets.token_urlsafe(8)}"
        token = create_access_token({
            "sub": str(admin.account_id),
            "username": admin.username,
            "role": admin.role,
            "impersonate_landlord_id": landlord.account_id,
            "impersonate_session_id": session_id,
        })

        await AuditLogger(self.uow).log(
            action="ADMIN_IMPERSONATE_START",
            actor_id=admin.account_id,
            actor_username=admin.username,
            actor_ip=cmd.actor_ip,
            target_type="account",
            target_id=landlord.account_id,
            description=(
                f"Bắt đầu impersonate landlord {landlord.username} "
                f"(session {session_id})"
            ),
        )
        await self.uow.commit()

        return ImpersonateResult(access_token=token, impersonate_session_id=session_id)


@dataclass
class ExitImpersonateCommand:
    admin_account_id: int
    admin_username: str
    impersonate_session_id: str | None
    actor_ip: str | None


class ExitImpersonateHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: ExitImpersonateCommand) -> str:
        admin = await self.uow.accounts.get(cmd.admin_account_id)
        if admin is None or admin.role != ROLE_ADMIN:
            raise DomainError("Chỉ admin mới có thể thoát impersonate")

        token = create_access_token({
            "sub": str(admin.account_id),
            "username": admin.username,
            "role": admin.role,
        })

        await AuditLogger(self.uow).log(
            action="ADMIN_IMPERSONATE_END",
            actor_id=admin.account_id,
            actor_username=admin.username,
            actor_ip=cmd.actor_ip,
            description=f"Thoát impersonate (session {cmd.impersonate_session_id})",
        )
        await self.uow.commit()
        return token
