"""Login command + handler."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import AuthorizationError, ForbiddenError
from app.utils.security import verify_password, create_access_token, create_refresh_token


@dataclass
class LoginCommand:
    username: str
    password: str
    actor_ip: str | None = None


@dataclass
class LoginResult:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    account_id: int = 0
    username: str = ""
    role: int = 0
    full_name: str | None = None
    must_change_password: int = 0


class LoginHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: LoginCommand) -> LoginResult:
        audit = AuditLogger(self.uow)
        account = await self.uow.accounts.find_by_username(cmd.username)
        if not account:
            await audit.log(
                action="LOGIN_FAIL", actor_id=None, actor_username=cmd.username,
                actor_ip=cmd.actor_ip, target_type="account",
                description=f"Tài khoản không tồn tại: {cmd.username}",
            )
            await self.uow.commit()
            raise AuthorizationError("Sai tên đăng nhập hoặc mật khẩu")

        if not verify_password(cmd.password, account.password):
            await audit.log(
                action="LOGIN_FAIL", actor_id=account.account_id, actor_username=account.username,
                actor_ip=cmd.actor_ip, target_type="account", target_id=account.account_id,
                description="Sai mật khẩu",
            )
            await self.uow.commit()
            raise AuthorizationError("Sai tên đăng nhập hoặc mật khẩu")

        if not account.is_active():
            await audit.log(
                action="LOGIN_FAIL", actor_id=account.account_id, actor_username=account.username,
                actor_ip=cmd.actor_ip, target_type="account", target_id=account.account_id,
                description="Tài khoản đã bị khóa",
            )
            await self.uow.commit()
            raise ForbiddenError("Tài khoản đã bị khóa")

        await audit.log(
            action="LOGIN_SUCCESS", actor_id=account.account_id, actor_username=account.username,
            actor_ip=cmd.actor_ip, target_type="account", target_id=account.account_id,
            description="Đăng nhập thành công",
        )
        await self.uow.commit()

        token_data = {"sub": str(account.account_id), "username": account.username, "role": account.role}
        return LoginResult(
            access_token=create_access_token(token_data),
            refresh_token=create_refresh_token(token_data),
            account_id=account.account_id,
            username=account.username,
            role=account.role,
            full_name=account.full_name,
            must_change_password=account.must_change_password,
        )
