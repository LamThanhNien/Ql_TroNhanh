"""Residence declaration router (CT01 tạm trú tạm vắng)."""

from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.api.dependencies import AuditActor, get_audit_actor, get_uow, require_role
from app.application.commands.residence.declaration_commands import (
    AddOccupantCommand, AddOccupantHandler,
    CreateDeclarationCommand, CreateDeclarationHandler,
    FinalizeDeclarationCommand, FinalizeDeclarationHandler,
    MarkOccupantRegisteredCommand, MarkOccupantRegisteredHandler,
)
from app.application.queries.residence.declaration_queries import (
    GetDeclarationHandler, GetDeclarationQuery,
    GetMyResidenceHandler, GetMyResidenceQuery,
    ListDeclarationsByLandlordHandler, ListDeclarationsByLandlordQuery,
)
from app.application.services.ct01_export_service import Ct01ExportService
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.entities.residence_declaration import ResidenceDeclaration
from app.domain.exceptions import DomainError, NotFoundError
from app.schemas.common import APIResponse
from app.utils.error_messages import exception_to_user_message
from app.utils.private_storage import resolve_private_path


router = APIRouter(prefix="/residence", tags=["Residence Declarations"])


# ── Request bodies ───────────────────────────────────────────────────────────

class CreateDeclarationBody(BaseModel):
    room_id: int
    contract_id: int | None = None
    notes: str | None = None
    validity_days: int = 365
    # CT01 metadata (TT 66/2023/TT-BCA)
    target_authority: str | None = None
    place_of_filing: str | None = None
    declaration_date: str | None = None  # ISO YYYY-MM-DD


class AddOccupantBody(BaseModel):
    customer_id: int
    relationship_to_host: str = "THUÊ"
    already_registered_elsewhere: bool = False
    confirmation_note: str | None = None


class MarkOccupantBody(BaseModel):
    already_registered: bool
    confirmation_note: str | None = None


# ── Authorization helpers ────────────────────────────────────────────────────

async def _load_decl_or_404(uow: IUnitOfWork, declaration_id: int) -> ResidenceDeclaration:
    decl = await uow.residence_declarations.get_with_occupants(declaration_id)
    if not decl:
        raise HTTPException(status_code=404, detail="Tờ khai không tồn tại")
    return decl


def _assert_landlord_owns(decl: ResidenceDeclaration, user: Account) -> None:
    """Admin (role 0) bypasses; landlord (role 1) must own the declaration."""
    if user.role == Account.ROLE_ADMIN:
        return
    if decl.landlord_account_id != user.account_id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền truy cập tờ khai này")


# ── View serializer ──────────────────────────────────────────────────────────

def _view_to_dict(v) -> dict:
    return {
        "declaration_id": v.declaration_id,
        "room_id": v.room_id,
        "room_number": v.room_number,
        "contract_id": v.contract_id,
        "landlord_account_id": v.landlord_account_id,
        "status": v.status,
        "submitted_at": v.submitted_at,
        "expires_at": v.expires_at,
        "ct01_pdf_path": v.ct01_pdf_path,
        "notes": v.notes,
        "target_authority": getattr(v, "target_authority", None),
        "place_of_filing": getattr(v, "place_of_filing", None),
        "declaration_date": str(getattr(v, "declaration_date", None)) if getattr(v, "declaration_date", None) else None,
        "occupants": [{
            "occupant_id": o.occupant_id,
            "customer_id": o.customer_id,
            "full_name": o.full_name,
            "cccd": o.cccd,
            "date_of_birth": o.date_of_birth,
            "gender": o.gender,
            "permanent_address": o.permanent_address,
            "relationship_to_host": o.relationship_to_host,
            "already_registered_elsewhere": o.already_registered_elsewhere,
            "registration_confirmed_at": o.registration_confirmed_at,
            "confirmation_note": o.confirmation_note,
        } for o in v.occupants],
    }


# ── Landlord endpoints (role 0, 1) ───────────────────────────────────────────

@router.get("/declarations")
async def list_declarations(
    room_id: int | None = None,
    user: Account = Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    views = await ListDeclarationsByLandlordHandler(uow).handle(
        ListDeclarationsByLandlordQuery(landlord_account_id=user.account_id, room_id=room_id)
    )
    return APIResponse(data=[_view_to_dict(v) for v in views])


@router.get("/declarations/{declaration_id}")
async def get_declaration(
    declaration_id: int,
    user: Account = Depends(require_role(0, 1, 2)),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        view = await GetDeclarationHandler(uow).handle(GetDeclarationQuery(declaration_id=declaration_id))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))

    if user.role == Account.ROLE_TENANT:
        customer = await uow.customers.find_by_account_id(user.account_id)
        if not customer or not any(o.customer_id == customer.customer_id for o in view.occupants):
            raise HTTPException(status_code=403, detail="Bạn không có quyền xem tờ khai này")
    else:
        # Landlord/Admin — enforce ownership
        if user.role == Account.ROLE_LANDLORD and view.landlord_account_id != user.account_id:
            raise HTTPException(status_code=403, detail="Bạn không có quyền truy cập tờ khai này")
    return APIResponse(data=_view_to_dict(view))


@router.post("/declarations")
async def create_declaration(
    body: CreateDeclarationBody,
    user: Account = Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    from datetime import date
    decl_date = None
    if body.declaration_date:
        try:
            decl_date = date.fromisoformat(body.declaration_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="declaration_date phải dạng YYYY-MM-DD")
    try:
        decl = await CreateDeclarationHandler(uow).handle(CreateDeclarationCommand(
            room_id=body.room_id,
            landlord_account_id=user.account_id,
            contract_id=body.contract_id,
            notes=body.notes,
            validity_days=body.validity_days,
            target_authority=body.target_authority,
            place_of_filing=body.place_of_filing,
            declaration_date=decl_date,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đã tạo tờ khai mới", data={"declaration_id": decl.declaration_id})


@router.post("/declarations/{declaration_id}/occupants")
async def add_occupant(
    declaration_id: int,
    body: AddOccupantBody,
    user: Account = Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    decl = await _load_decl_or_404(uow, declaration_id)
    _assert_landlord_owns(decl, user)

    try:
        occ = await AddOccupantHandler(uow).handle(AddOccupantCommand(
            declaration_id=declaration_id,
            customer_id=body.customer_id,
            relationship_to_host=body.relationship_to_host,
            already_registered_elsewhere=body.already_registered_elsewhere,
            confirmation_note=body.confirmation_note,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đã thêm người vào tờ khai", data={"occupant_id": occ.occupant_id})


@router.patch("/declarations/{declaration_id}/occupants/{occupant_id}")
async def mark_occupant(
    declaration_id: int,
    occupant_id: int,
    body: MarkOccupantBody,
    user: Account = Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    decl = await _load_decl_or_404(uow, declaration_id)
    _assert_landlord_owns(decl, user)
    if not any(o.occupant_id == occupant_id for o in decl.occupants):
        raise HTTPException(status_code=404, detail="Người trong tờ khai không tồn tại")

    try:
        await MarkOccupantRegisteredHandler(uow).handle(MarkOccupantRegisteredCommand(
            occupant_id=occupant_id,
            already_registered=body.already_registered,
            confirmation_note=body.confirmation_note,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đã cập nhật trạng thái đăng ký")


@router.post("/declarations/{declaration_id}/finalize")
async def finalize_declaration(
    declaration_id: int,
    user: Account = Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    decl = await _load_decl_or_404(uow, declaration_id)
    _assert_landlord_owns(decl, user)

    pdf_service = Ct01ExportService(uow)
    try:
        decl = await FinalizeDeclarationHandler(uow, pdf_service).handle(
            FinalizeDeclarationCommand(
                declaration_id=declaration_id,
                actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
            )
        )
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(
        message="Đã tạo tờ khai CT01",
        data={"declaration_id": decl.declaration_id, "ct01_pdf_path": decl.ct01_pdf_path},
    )


@router.get("/declarations/{declaration_id}/ct01.pdf")
async def download_ct01(
    declaration_id: int,
    user: Account = Depends(require_role(0, 1, 2)),
    uow: IUnitOfWork = Depends(get_uow),
):
    decl = await _load_decl_or_404(uow, declaration_id)
    if not decl.ct01_pdf_path:
        raise HTTPException(status_code=404, detail="Chưa có file CT01")

    if user.role == Account.ROLE_TENANT:
        customer = await uow.customers.find_by_account_id(user.account_id)
        if not customer or not any(o.customer_id == customer.customer_id for o in decl.occupants):
            raise HTTPException(status_code=403, detail="Bạn không có quyền tải tờ khai này")
    else:
        if user.role == Account.ROLE_LANDLORD and decl.landlord_account_id != user.account_id:
            raise HTTPException(status_code=403, detail="Bạn không có quyền truy cập tờ khai này")

    abs_path = resolve_private_path(decl.ct01_pdf_path)
    if not abs_path or not os.path.exists(abs_path):
        raise HTTPException(status_code=404, detail="File không tồn tại")
    return FileResponse(abs_path, media_type="application/pdf", filename=f"CT01_{declaration_id}.pdf")


# ── Tenant endpoints (role 2) ────────────────────────────────────────────────

@router.get("/my-residence")
async def get_my_residence(
    user: Account = Depends(require_role(2)),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        view = await GetMyResidenceHandler(uow).handle(GetMyResidenceQuery(account_id=user.account_id))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))
    return APIResponse(data=_view_to_dict(view) if view else None)
