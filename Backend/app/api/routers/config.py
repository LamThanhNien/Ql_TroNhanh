"""Config router — thin layer delegating to command/query handlers."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.dependencies import (
    AuditActor, get_audit_actor, get_current_user, get_uow, require_role,
)
from app.application.commands.config.update_config import UpdateConfigCommand, UpdateConfigHandler
from app.application.queries.config.get_config import GetConfigHandler, GetConfigQuery
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.schemas.common import APIResponse

router = APIRouter(prefix="/config", tags=["System Config"])


class ConfigUpdateBody(BaseModel):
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


@router.get("")
async def get_config(user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow)):
    config = await GetConfigHandler(uow).handle(GetConfigQuery())
    if not config:
        return APIResponse(data=None)
    return APIResponse(data={
        "config_id": config.config_id,
        "website_name": config.website_name,
        "logo_url": config.logo_url,
        "contact_phone": config.contact_phone,
        "contact_email": config.contact_email,
        "address": config.address,
        "payment_api_key": config.payment_api_key,
        "payment_secret_key": "***" if config.payment_secret_key else None,
        "payment_return_url": config.payment_return_url,
        "momo_partner_code": config.momo_partner_code,
        "bank_short_code": config.bank_short_code,
        "bank_account_number": config.bank_account_number,
        "bank_account_name": config.bank_account_name,
        "sepay_webhook_token": "***" if config.sepay_webhook_token else None,
        "electric_price": config.electric_price,
        "water_price": config.water_price,
        "tax_threshold_vnd": config.tax_threshold_vnd,
        "tax_vat_rate": config.tax_vat_rate,
        "tax_pit_rate": config.tax_pit_rate,
        "tax_pit_basis": config.tax_pit_basis,
        "tax_business_code": config.tax_business_code,
        "tax_authority_name": config.tax_authority_name,
        "tax_authority_code": config.tax_authority_code,
        "tax_declaration_kind": config.tax_declaration_kind,
        "tax_declaration_supplement_no": config.tax_declaration_supplement_no,
        "tax_business_address": config.tax_business_address,
        "tax_business_district": config.tax_business_district,
        "tax_business_province": config.tax_business_province,
        "tax_law_reference": config.tax_law_reference,
        "meter_mode": config.meter_mode,
    })


@router.put("")
async def update_config(
    data: ConfigUpdateBody,
    user: Account = Depends(get_current_user),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    if user.role not in (0, 1):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Không có quyền truy cập")
    if data.meter_mode is not None and user.role != 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ admin được đổi chế độ ghi chỉ số điện nước",
        )

    await UpdateConfigHandler(uow).handle(UpdateConfigCommand(
        website_name=data.website_name,
        logo_url=data.logo_url,
        contact_phone=data.contact_phone,
        contact_email=data.contact_email,
        address=data.address,
        payment_api_key=data.payment_api_key,
        payment_secret_key=data.payment_secret_key,
        payment_return_url=data.payment_return_url,
        momo_partner_code=data.momo_partner_code,
        bank_short_code=data.bank_short_code,
        bank_account_number=data.bank_account_number,
        bank_account_name=data.bank_account_name,
        sepay_webhook_token=data.sepay_webhook_token,
        electric_price=data.electric_price,
        water_price=data.water_price,
        tax_threshold_vnd=data.tax_threshold_vnd,
        tax_vat_rate=data.tax_vat_rate,
        tax_pit_rate=data.tax_pit_rate,
        tax_pit_basis=data.tax_pit_basis,
        tax_business_code=data.tax_business_code,
        tax_authority_name=data.tax_authority_name,
        tax_authority_code=data.tax_authority_code,
        tax_declaration_kind=data.tax_declaration_kind,
        tax_declaration_supplement_no=data.tax_declaration_supplement_no,
        tax_business_address=data.tax_business_address,
        tax_business_district=data.tax_business_district,
        tax_business_province=data.tax_business_province,
        tax_law_reference=data.tax_law_reference,
        meter_mode=data.meter_mode,
        actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
    ))
    return APIResponse(message="Cập nhật cấu hình thành công")


class MeterModeBody(BaseModel):
    meter_mode: str


@router.patch("/meter-mode")
async def update_meter_mode(
    data: MeterModeBody,
    _user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    if data.meter_mode not in ("MANUAL", "IOT"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="meter_mode phải là 'MANUAL' hoặc 'IOT'",
        )
    await UpdateConfigHandler(uow).handle(UpdateConfigCommand(
        meter_mode=data.meter_mode,
        actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
    ))
    return APIResponse(message="Đã cập nhật chế độ ghi chỉ số", data={"meter_mode": data.meter_mode})
