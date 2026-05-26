"""Admin router — CRUD landlords, lock/reset/impersonate, stats, audit.

All endpoints require role=0 (Admin). Mutation endpoints below operate on
the GLOBAL admin scope (no impersonate); landlord-data mutations must go
through the impersonate flow.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy import select

from app.api.dependencies import AuditActor, get_audit_actor, get_uow, require_admin
from app.application.commands.admin.create_landlord import (
    CreateLandlordCommand,
    CreateLandlordHandler,
)
from app.application.commands.admin.impersonate import (
    ExitImpersonateCommand,
    ExitImpersonateHandler,
    ImpersonateCommand,
    ImpersonateHandler,
)
from app.application.commands.admin.lock_landlord import (
    LockLandlordCommand,
    LockLandlordHandler,
)
from app.application.commands.admin.reset_password import (
    ResetLandlordPasswordCommand,
    ResetLandlordPasswordHandler,
)
from app.application.queries.admin.get_landlord_details import (
    GetLandlordDetailsHandler,
)
from app.application.queries.admin.get_stats import GetAdminStatsHandler
from app.application.queries.admin.list_landlords import (
    ListLandlordsHandler,
    ListLandlordsQuery,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.schemas.admin import (
    AdminStatsResponse,
    CreateLandlordRequest,
    CreateLandlordResponse,
    ImpersonateResponse,
    LandlordDetailsResponse,
    LandlordListResponse,
    LandlordSummary,
    LockLandlordRequest,
    ResetPasswordResponse,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats", response_model=AdminStatsResponse)
async def get_stats(
    uow: IUnitOfWork = Depends(get_uow),
    _: Account = Depends(require_admin()),
):
    s = await GetAdminStatsHandler(uow).handle()
    return AdminStatsResponse(
        total_landlords=s.total_landlords,
        total_landlords_active=s.total_landlords_active,
        total_landlords_locked=s.total_landlords_locked,
        total_rooms=s.total_rooms,
        total_rooms_occupied=s.total_rooms_occupied,
    )


@router.get("/landlords", response_model=LandlordListResponse)
async def list_landlords(
    search: str | None = Query(None),
    status_filter: int | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    uow: IUnitOfWork = Depends(get_uow),
    _: Account = Depends(require_admin()),
):
    rows, total = await ListLandlordsHandler(uow).handle(ListLandlordsQuery(
        search=search, status=status_filter, page=page, page_size=page_size,
    ))
    return LandlordListResponse(
        items=[LandlordSummary(
            account_id=r.account_id,
            username=r.username,
            full_name=r.full_name,
            tax_code=r.tax_code,
            house_address=r.house_address,
            status=r.status,
            room_count=r.room_count,
            occupied_rate=r.occupied_rate,
            created_date=r.created_date,
        ) for r in rows],
        total=total,
    )


@router.get("/landlords/{landlord_id}", response_model=LandlordDetailsResponse)
async def get_landlord(
    landlord_id: int,
    uow: IUnitOfWork = Depends(get_uow),
    _: Account = Depends(require_admin()),
):
    try:
        d = await GetLandlordDetailsHandler(uow).handle(landlord_id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return LandlordDetailsResponse(**d.__dict__)


@router.get("/landlords/{landlord_id}/config")
async def get_landlord_config(
    landlord_id: int,
    uow: IUnitOfWork = Depends(get_uow),
    _: Account = Depends(require_admin()),
):
    """Cross-tenant: read a landlord's system_config row. Returns defaults if
    the landlord has not yet created one."""
    from app.infrastructure.database.models.config import SystemConfig as SystemConfigModel

    session = uow.accounts.session  # type: ignore[attr-defined]
    target = await uow.accounts.get(landlord_id)
    if target is None or target.role != 1:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Landlord không tồn tại")

    row = (await session.execute(
        select(SystemConfigModel).where(
            SystemConfigModel.landlord_account_id == landlord_id
        ).limit(1)
    )).scalars().first()

    if not row:
        return {
            "config_id": None,
            "landlord_account_id": landlord_id,
            "website_name": None,
            "logo_url": None,
            "contact_phone": None,
            "contact_email": None,
            "address": None,
            "payment_api_key": None,
            "payment_return_url": None,
            "momo_partner_code": None,
            "bank_short_code": None,
            "bank_account_number": None,
            "bank_account_name": None,
            "electric_price": 3500,
            "water_price": 15000,
            "tax_threshold_vnd": 500_000_000,
            "tax_vat_rate": 0.05,
            "tax_pit_rate": 0.02,
            "tax_pit_basis": "EXCESS",
            "tax_business_code": "55203",
            "tax_authority_name": None,
            "tax_authority_code": None,
            "tax_declaration_kind": "FIRST",
            "tax_declaration_supplement_no": None,
            "tax_business_address": None,
            "tax_business_district": None,
            "tax_business_province": None,
            "tax_law_reference": None,
            "meter_mode": "MANUAL",
        }

    return {
        "config_id": row.config_id,
        "landlord_account_id": row.landlord_account_id,
        "website_name": row.website_name,
        "logo_url": row.logo_url,
        "contact_phone": row.contact_phone,
        "contact_email": row.contact_email,
        "address": row.address,
        "payment_api_key": row.payment_api_key,
        "payment_secret_key": "***" if row.payment_secret_key else None,
        "payment_return_url": row.payment_return_url,
        "momo_partner_code": row.momo_partner_code,
        "bank_short_code": row.bank_short_code,
        "bank_account_number": row.bank_account_number,
        "bank_account_name": row.bank_account_name,
        "sepay_webhook_token": "***" if row.sepay_webhook_token else None,
        "electric_price": row.electric_price,
        "water_price": row.water_price,
        "tax_threshold_vnd": row.tax_threshold_vnd,
        "tax_vat_rate": row.tax_vat_rate,
        "tax_pit_rate": row.tax_pit_rate,
        "tax_pit_basis": row.tax_pit_basis,
        "tax_business_code": row.tax_business_code,
        "tax_authority_name": row.tax_authority_name,
        "tax_authority_code": row.tax_authority_code,
        "tax_declaration_kind": row.tax_declaration_kind,
        "tax_declaration_supplement_no": row.tax_declaration_supplement_no,
        "tax_business_address": row.tax_business_address,
        "tax_business_district": row.tax_business_district,
        "tax_business_province": row.tax_business_province,
        "tax_law_reference": row.tax_law_reference,
        "meter_mode": row.meter_mode,
    }


class LandlordConfigUpdateBody(BaseModel):
    website_name: str | None = None
    logo_url: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    address: str | None = None
    payment_api_key: str | None = None
    payment_secret_key: str | None = None
    payment_return_url: str | None = None
    momo_partner_code: str | None = None
    bank_short_code: str | None = None
    bank_account_number: str | None = None
    bank_account_name: str | None = None
    sepay_webhook_token: str | None = None
    electric_price: int | None = None
    water_price: int | None = None
    tax_threshold_vnd: int | None = None
    tax_vat_rate: float | None = None
    tax_pit_rate: float | None = None
    tax_pit_basis: str | None = None
    tax_business_code: str | None = None
    tax_authority_name: str | None = None
    tax_authority_code: str | None = None
    tax_declaration_kind: str | None = None
    tax_declaration_supplement_no: int | None = None
    tax_business_address: str | None = None
    tax_business_district: str | None = None
    tax_business_province: str | None = None
    tax_law_reference: str | None = None
    meter_mode: str | None = None


@router.put("/landlords/{landlord_id}/config")
async def update_landlord_config(
    landlord_id: int,
    body: "LandlordConfigUpdateBody",
    uow: IUnitOfWork = Depends(get_uow),
    actor: AuditActor = Depends(get_audit_actor),
    _: Account = Depends(require_admin()),
):
    from app.application.services.audit_logger import AuditLogger
    from app.infrastructure.database.models.config import SystemConfig as SystemConfigModel

    session = uow.accounts.session  # type: ignore[attr-defined]
    target = await uow.accounts.get(landlord_id)
    if target is None or target.role != 1:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Landlord không tồn tại")

    row = (await session.execute(
        select(SystemConfigModel).where(
            SystemConfigModel.landlord_account_id == landlord_id
        ).limit(1)
    )).scalars().first()

    if row is None:
        row = SystemConfigModel(landlord_account_id=landlord_id)
        session.add(row)

    payload = body.model_dump(exclude_unset=True)
    for key, value in payload.items():
        if value is None:
            continue
        if key == "sepay_webhook_token" and value == "***":
            continue
        if key == "payment_secret_key" and value == "***":
            continue
        setattr(row, key, value)

    await session.flush()

    await AuditLogger(uow).log(
        action="ADMIN_UPDATE_LANDLORD_CONFIG",
        actor_id=actor.actor_id,
        actor_username=actor.actor_username,
        actor_ip=actor.actor_ip,
        target_type="system_config",
        target_id=row.config_id,
        description=f"Admin cập nhật config cho landlord #{landlord_id}",
    )
    await uow.commit()

    return {"message": "Cập nhật cấu hình chủ trọ thành công", "landlord_account_id": landlord_id}


@router.get("/landlords/{landlord_id}/rooms")
async def list_landlord_rooms(
    landlord_id: int,
    uow: IUnitOfWork = Depends(get_uow),
    _: Account = Depends(require_admin()),
):
    """Cross-tenant: list rooms belonging to a specific landlord. Used by the
    admin IoT-assign dialog so devices can be bound to the correct landlord+room."""
    from app.infrastructure.database.models.room import Room

    session = uow.accounts.session  # type: ignore[attr-defined]
    rows = (await session.execute(
        select(Room).where(Room.landlord_account_id == landlord_id).order_by(Room.room_number)
    )).scalars().all()
    return [
        {
            "room_id": r.room_id,
            "room_number": r.room_number,
            "status": r.status,
            "landlord_account_id": r.landlord_account_id,
        }
        for r in rows
    ]


@router.post(
    "/landlords",
    response_model=CreateLandlordResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_landlord(
    body: CreateLandlordRequest,
    uow: IUnitOfWork = Depends(get_uow),
    actor: AuditActor = Depends(get_audit_actor),
    _: Account = Depends(require_admin()),
):
    try:
        result = await CreateLandlordHandler(uow).handle(CreateLandlordCommand(
            username=body.username,
            full_name=body.full_name,
            tax_code=body.tax_code,
            house_address=body.house_address,
            phone=body.phone,
            email=body.email,
            cccd=body.cccd,
            actor_id=actor.actor_id,
            actor_username=actor.actor_username,
            actor_ip=actor.actor_ip,
        ))
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except DomainError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return CreateLandlordResponse(
        account_id=result.account_id,
        username=result.username,
        temp_password=result.temp_password,
    )


@router.patch("/landlords/{landlord_id}/lock", status_code=status.HTTP_204_NO_CONTENT)
async def lock_landlord(
    landlord_id: int,
    body: LockLandlordRequest,
    uow: IUnitOfWork = Depends(get_uow),
    actor: AuditActor = Depends(get_audit_actor),
    _: Account = Depends(require_admin()),
):
    try:
        await LockLandlordHandler(uow).handle(LockLandlordCommand(
            landlord_account_id=landlord_id,
            locked=body.locked,
            reason=body.reason,
            actor_id=actor.actor_id,
            actor_username=actor.actor_username,
            actor_ip=actor.actor_ip,
        ))
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except DomainError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/landlords/{landlord_id}/reset-password", response_model=ResetPasswordResponse)
async def reset_password(
    landlord_id: int,
    uow: IUnitOfWork = Depends(get_uow),
    actor: AuditActor = Depends(get_audit_actor),
    _: Account = Depends(require_admin()),
):
    try:
        result = await ResetLandlordPasswordHandler(uow).handle(
            ResetLandlordPasswordCommand(
                landlord_account_id=landlord_id,
                actor_id=actor.actor_id,
                actor_username=actor.actor_username,
                actor_ip=actor.actor_ip,
            )
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except DomainError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return ResetPasswordResponse(temp_password=result.temp_password)


@router.post("/impersonate/exit", response_model=dict)
async def exit_impersonate(
    uow: IUnitOfWork = Depends(get_uow),
    actor: AuditActor = Depends(get_audit_actor),
    admin: Account = Depends(require_admin()),
):
    """Exit impersonate mode. Must be registered BEFORE /impersonate/{landlord_id}
    so the path "exit" doesn't get parsed as a landlord_id."""
    from app.utils.tenant_context import get_tenant_scope

    scope = get_tenant_scope()
    sess_id = scope.impersonate_session_id if scope and scope.is_impersonating else None

    token = await ExitImpersonateHandler(uow).handle(ExitImpersonateCommand(
        admin_account_id=admin.account_id,
        admin_username=admin.username,
        impersonate_session_id=sess_id,
        actor_ip=actor.actor_ip,
    ))
    return {"access_token": token, "token_type": "bearer"}


@router.post("/impersonate/{landlord_id}", response_model=ImpersonateResponse)
async def impersonate(
    landlord_id: int,
    request: Request,
    uow: IUnitOfWork = Depends(get_uow),
    actor: AuditActor = Depends(get_audit_actor),
    admin: Account = Depends(require_admin()),
):
    try:
        result = await ImpersonateHandler(uow).handle(ImpersonateCommand(
            admin_account_id=admin.account_id,
            admin_username=admin.username,
            target_landlord_id=landlord_id,
            actor_ip=actor.actor_ip,
        ))
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except DomainError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return ImpersonateResponse(
        access_token=result.access_token,
        impersonate_landlord_id=landlord_id,
        impersonate_session_id=result.impersonate_session_id,
    )


@router.get("/audit")
async def list_audit(
    landlord_id: int | None = Query(None),
    action: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    uow: IUnitOfWork = Depends(get_uow),
    _: Account = Depends(require_admin()),
):
    items, total = await uow.activity_logs.list(
        landlord_account_id=landlord_id,
        action=action,
        page=page,
        page_size=page_size,
    )
    return {
        "items": [
            {
                "log_id": it.id,
                "landlord_account_id": it.landlord_account_id,
                "actor_id": it.account_id,
                "actor_username": it.username,
                "actor_role": it.actor_role,
                "impersonated_landlord_id": it.impersonated_landlord_id,
                "action": it.action,
                "target_type": it.target_type,
                "target_id": it.target_id,
                "description": it.description,
                "ip_address": it.ip_address,
                "created_date": it.created_date,
            }
            for it in items
        ],
        "total": total,
    }
