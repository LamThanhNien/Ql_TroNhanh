"""FastAPI dependencies for Clean Architecture."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from app.application.unit_of_work import IUnitOfWork
from app.database import async_session
from app.domain.entities.account import Account
from app.domain.value_objects.tenant_scope import (
    ROLE_ADMIN,
    ROLE_LANDLORD,
    ROLE_TENANT,
    TenantScope,
)
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.config import get_settings
from app.infrastructure.iot.mqtt_service_client import MqttServiceClient
from app.utils.security import decode_token
from app.utils.tenant_context import set_tenant_scope

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def get_mqtt_client() -> MqttServiceClient:
    return MqttServiceClient(get_settings().mqtt_service_url)


async def get_uow() -> IUnitOfWork:
    """Yield a Unit of Work scoped to the request."""
    async with async_session() as session:
        uow = SqlAlchemyUnitOfWork(session)
        try:
            yield uow
        except Exception:
            await uow.rollback()
            raise


async def _resolve_tenant_scope(user: Account, payload: dict, uow: IUnitOfWork) -> TenantScope:
    if user.role == ROLE_ADMIN:
        impersonate_id = payload.get("impersonate_landlord_id")
        impersonate_session = payload.get("impersonate_session_id")
        if impersonate_id is not None:
            return TenantScope(
                actor_account_id=user.account_id,
                role=ROLE_ADMIN,
                landlord_account_id=int(impersonate_id),
                is_impersonating=True,
                impersonate_session_id=impersonate_session,
            )
        return TenantScope(
            actor_account_id=user.account_id,
            role=ROLE_ADMIN,
            landlord_account_id=None,
        )

    if user.role == ROLE_LANDLORD:
        return TenantScope(
            actor_account_id=user.account_id,
            role=ROLE_LANDLORD,
            landlord_account_id=user.account_id,
        )

    customer = await uow.customers.find_by_account_id(user.account_id)
    if customer is None or getattr(customer, "landlord_account_id", None) is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tenant chưa được liên kết với chủ trọ",
        )
    return TenantScope(
        actor_account_id=user.account_id,
        role=ROLE_TENANT,
        landlord_account_id=customer.landlord_account_id,
    )


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    uow: IUnitOfWork = Depends(get_uow),
) -> Account:
    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token không hợp lệ")

    account_id = payload.get("sub")
    if account_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token không hợp lệ")

    user = await uow.accounts.get(int(account_id))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Tài khoản không tồn tại")
    if user.status == 0:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tài khoản đã bị khóa")

    scope = await _resolve_tenant_scope(user, payload, uow)
    set_tenant_scope(scope)
    return user


def require_role(*roles: int):
    async def role_checker(user: Account = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Không có quyền truy cập")
        return user
    return role_checker


def require_admin():
    return require_role(ROLE_ADMIN)


def require_landlord():
    return require_role(ROLE_LANDLORD)


def require_landlord_or_admin_impersonating():
    """Mutations on landlord-scoped data: landlord OR admin in impersonate mode."""
    from app.utils.tenant_context import require_tenant_scope

    async def checker(user: Account = Depends(get_current_user)):
        scope = require_tenant_scope()
        if not scope.can_mutate_landlord_data():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin phải impersonate landlord trước khi thực hiện thay đổi",
            )
        return user

    return checker


@dataclass(frozen=True)
class AuditActor:
    actor_id: int | None
    actor_username: str | None
    actor_ip: str | None
    impersonated_landlord_id: int | None = None


def _client_ip(request: Request) -> str | None:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else None


async def get_audit_actor(
    request: Request,
    user: Account = Depends(get_current_user),
) -> AuditActor:
    from app.utils.tenant_context import get_tenant_scope

    scope = get_tenant_scope()
    impersonated = scope.landlord_account_id if scope and scope.is_impersonating else None
    return AuditActor(
        actor_id=user.account_id,
        actor_username=user.username,
        actor_ip=_client_ip(request),
        impersonated_landlord_id=impersonated,
    )


async def get_audit_actor_optional(request: Request) -> AuditActor:
    """For endpoints without auth (login). Actor identity captured later."""
    return AuditActor(actor_id=None, actor_username=None, actor_ip=_client_ip(request))
