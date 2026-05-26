from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.activity_log import ActivityLog
from app.domain.entities.landlord_profile import LandlordProfile


@dataclass
class UpdateLandlordProfileCommand:
    account_id: int
    username: str | None
    ip_address: str | None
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
    first_declaration_date: date | None = None
    first_declaration_no: str | None = None


class UpdateLandlordProfileHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: UpdateLandlordProfileCommand) -> LandlordProfile:
        resolved_permanent = cmd.permanent_address if cmd.permanent_address is not None else cmd.address
        existing = await self.uow.landlord_profile.get_singleton()
        saved = await self.uow.landlord_profile.upsert(LandlordProfile(
            id=existing.id if existing else None,
            full_name=cmd.full_name if cmd.full_name is not None else (existing.full_name if existing else ""),
            phone=cmd.phone,
            email=cmd.email,
            cccd=cmd.cccd,
            cccd_issue_date=cmd.cccd_issue_date,
            cccd_issue_place=cmd.cccd_issue_place,
            date_of_birth=cmd.date_of_birth,
            gender=cmd.gender,
            place_of_origin=cmd.place_of_origin,
            address=resolved_permanent,
            permanent_address=resolved_permanent,
            house_address=cmd.house_address,
            tax_code=cmd.tax_code,
            invoice_symbol=cmd.invoice_symbol,
            invoice_form=cmd.invoice_form,
            first_declaration_date=cmd.first_declaration_date,
            first_declaration_no=cmd.first_declaration_no,
        ))
        await self.uow.activity_logs.add(ActivityLog(
            id=None,
            action="UPDATE_LANDLORD_PROFILE",
            account_id=cmd.account_id,
            username=cmd.username,
            target_type="landlord_profile",
            description="Cập nhật thông tin chủ nhà",
            ip_address=cmd.ip_address or "unknown",
        ))
        await self.uow.commit()
        return saved
