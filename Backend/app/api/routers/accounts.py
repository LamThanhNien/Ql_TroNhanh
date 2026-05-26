"""Accounts router - thin layer delegating to command/query handlers."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.dependencies import AuditActor, get_audit_actor, get_mqtt_client, get_uow, require_role
from app.application.commands.accounts.crud import (
    CreateAccountCommand,
    CreateAccountHandler,
    UpdateAccountCommand,
    UpdateAccountHandler,
    UpdateAccountStatusCommand,
    UpdateAccountStatusHandler,
)
from app.application.commands.accounts.toggle_iot import (
    ToggleLandlordIotCommand,
    ToggleLandlordIotHandler,
)
from app.application.commands.iot.auto_fill_readings import AutoFillReadingsHandler
from app.application.queries.accounts.get_accounts import (
    GetAccountHandler,
    GetAccountQuery,
    GetAccountsHandler,
    GetAccountsQuery,
)
from app.application.services.iot_snapshot_and_unassign import (
    IotSnapshotAndUnassignService,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.infrastructure.iot.mqtt_service_client import MqttServiceClient
from app.schemas.common import APIResponse, PaginationMeta
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/accounts", tags=["Accounts"])


class AccountCreateBody(BaseModel):
    username: str
    full_name: str
    role: int = 2
    password: str | None = None
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None


class AccountUpdateBody(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    role: int | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None


class AccountStatusBody(BaseModel):
    status: int


class AccountIotEnabledBody(BaseModel):
    iot_enabled: int  # 0 or 1


def _account_dict(account):
    return {
        "account_id": account.account_id,
        "username": account.username,
        "full_name": account.full_name,
        "phone": account.phone,
        "email": account.email,
        "cccd": account.cccd,
        "role": account.role,
        "status": account.status,
        "must_change_password": account.must_change_password,
        "iot_enabled": account.iot_enabled,
        "created_date": str(account.created_date) if account.created_date else None,
    }


@router.get("")
async def list_accounts(
    page: int = 1,
    page_size: int = 20,
    role: int | None = None,
    status: int | None = None,
    search: str | None = None,
    user=Depends(require_role(0)),
    uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetAccountsHandler(uow).handle(
        GetAccountsQuery(
            page=page,
            page_size=page_size,
            role=role,
            status=status,
            search=search,
        )
    )
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[_account_dict(account) for account in result.accounts],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=result.total,
            total_pages=total_pages,
        ),
    )


@router.get("/{account_id}")
async def get_account(
    account_id: int,
    user=Depends(require_role(0)),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        account = await GetAccountHandler(uow).handle(
            GetAccountQuery(account_id=account_id)
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Tài khoản không tồn tại")
    return APIResponse(data=_account_dict(account))


@router.post("")
async def create_account(
    data: AccountCreateBody,
    user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        account = await CreateAccountHandler(uow).handle(
            CreateAccountCommand(
                username=data.username,
                password=data.password or data.username,
                full_name=data.full_name,
                role=data.role,
                phone=data.phone or None,
                email=data.email or None,
                cccd=data.cccd or None,
                date_of_birth=data.date_of_birth or None,
                gender=data.gender or None,
                place_of_origin=data.place_of_origin or None,
                permanent_address=data.permanent_address or None,
                actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
            )
        )
    except ConflictError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Tạo tài khoản thành công", data=_account_dict(account))


@router.put("/{account_id}")
async def update_account(
    account_id: int,
    data: AccountUpdateBody,
    user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        account = await UpdateAccountHandler(uow).handle(
            UpdateAccountCommand(
                account_id=account_id,
                full_name=data.full_name,
                phone=data.phone,
                email=data.email,
                cccd=data.cccd,
                role=data.role,
                date_of_birth=data.date_of_birth,
                gender=data.gender,
                place_of_origin=data.place_of_origin,
                permanent_address=data.permanent_address,
                actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Tài khoản không tồn tại")
    except ConflictError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(
        message="Cập nhật tài khoản thành công",
        data=_account_dict(account),
    )


@router.patch("/{account_id}/status")
async def update_status(
    account_id: int,
    data: AccountStatusBody,
    user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    if account_id == user.account_id and data.status == 0:
        raise HTTPException(status_code=400, detail="Không thể tự khóa tài khoản của chính mình")
    try:
        await UpdateAccountStatusHandler(uow).handle(
            UpdateAccountStatusCommand(
                account_id=account_id, status=data.status,
                actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Tài khoản không tồn tại")
    return APIResponse(message="Cập nhật trạng thái thành công")


@router.patch("/{account_id}/iot-enabled")
async def update_iot_enabled(
    account_id: int,
    data: AccountIotEnabledBody,
    user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
):
    auto_fill = AutoFillReadingsHandler(uow, mqtt)
    snapshot_service = IotSnapshotAndUnassignService(uow, auto_fill)
    try:
        account = await ToggleLandlordIotHandler(uow, snapshot_service).handle(
            ToggleLandlordIotCommand(
                account_id=account_id,
                iot_enabled=data.iot_enabled,
                actor_id=audit.actor_id,
                actor_username=audit.actor_username,
                actor_ip=audit.actor_ip,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Tài khoản không tồn tại")
    except DomainError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return APIResponse(
        message="Cập nhật trạng thái IoT thành công",
        data=_account_dict(account),
    )
