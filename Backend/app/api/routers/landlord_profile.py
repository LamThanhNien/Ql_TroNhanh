"""Landlord Profile router — single-record profile for contract generation."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.api.dependencies import get_uow, require_role
from app.application.commands.landlord_profile.update_profile import (
    UpdateLandlordProfileCommand,
    UpdateLandlordProfileHandler,
)
from app.application.queries.landlord_profile.get_profile import GetLandlordProfileHandler
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.landlord_profile import LandlordProfile
from app.schemas.common import APIResponse


class LandlordProfileBody(BaseModel):
    full_name: str | None = None
    cccd: str | None = None
    cccd_issue_date: str | None = None
    cccd_issue_place: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    address: str | None = None
    permanent_address: str | None = None
    phone: str | None = None
    email: str | None = None
    house_address: str | None = None
    tax_code: str | None = None
    invoice_symbol: str | None = None
    invoice_form: str | None = None
    first_declaration_date: str | None = None
    first_declaration_no: str | None = None

router = APIRouter(prefix="/landlord-profile", tags=["Landlord Profile"])


def _profile_dict(p: LandlordProfile) -> dict:
    permanent = p.permanent_address or p.address
    return {
        "profile_id": p.id,
        "full_name": p.full_name,
        "cccd": p.cccd,
        "cccd_issue_date": p.cccd_issue_date,
        "cccd_issue_place": p.cccd_issue_place,
        "date_of_birth": p.date_of_birth,
        "gender": p.gender,
        "place_of_origin": p.place_of_origin,
        "address": permanent,
        "permanent_address": permanent,
        "phone": p.phone,
        "email": p.email,
        "house_address": p.house_address,
        "has_signature": bool(p.signature_image),
        "tax_code": p.tax_code,
        "invoice_symbol": p.invoice_symbol,
        "invoice_form": p.invoice_form,
        "first_declaration_date": str(p.first_declaration_date) if p.first_declaration_date else None,
        "first_declaration_no": p.first_declaration_no,
        "has_first_declaration": bool(p.first_declaration_date and p.first_declaration_no),
    }


@router.get("")
async def get_landlord_profile(
    _user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    profile = await GetLandlordProfileHandler(uow).handle()
    return APIResponse(data=_profile_dict(profile) if profile else None)


@router.put("")
async def update_landlord_profile(
    body: LandlordProfileBody,
    request: Request = None,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    ip = request.client.host if request and request.client else "unknown"
    parsed_first_date: date | None = None
    if body.first_declaration_date:
        try:
            parsed_first_date = date.fromisoformat(body.first_declaration_date)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="first_declaration_date phải dạng YYYY-MM-DD",
            )

    saved = await UpdateLandlordProfileHandler(uow).handle(UpdateLandlordProfileCommand(
        account_id=user.account_id,
        username=user.username,
        ip_address=ip,
        full_name=body.full_name,
        cccd=body.cccd,
        cccd_issue_date=body.cccd_issue_date,
        cccd_issue_place=body.cccd_issue_place,
        date_of_birth=body.date_of_birth,
        gender=body.gender,
        place_of_origin=body.place_of_origin,
        address=body.address,
        permanent_address=body.permanent_address,
        phone=body.phone,
        email=body.email,
        house_address=body.house_address,
        tax_code=body.tax_code,
        invoice_symbol=body.invoice_symbol,
        invoice_form=body.invoice_form,
        first_declaration_date=parsed_first_date,
        first_declaration_no=body.first_declaration_no,
    ))
    return APIResponse(message="Cập nhật thông tin chủ nhà thành công", data=_profile_dict(saved))
