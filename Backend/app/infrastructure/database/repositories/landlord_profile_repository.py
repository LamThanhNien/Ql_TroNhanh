"""Tenant-scoped landlord profile repository — one profile per landlord."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.landlord_profile import LandlordProfile as LandlordProfileEntity
from app.domain.repositories.landlord_profile_repository import ILandlordProfileRepository
from app.infrastructure.database.models.landlord_profile import LandlordProfile as LandlordProfileModel
from app.utils.tenant_context import require_tenant_scope


class SqlAlchemyLandlordProfileRepository(ILandlordProfileRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_entity(m: LandlordProfileModel) -> LandlordProfileEntity:
        return LandlordProfileEntity(
            id=m.profile_id,
            landlord_account_id=m.landlord_account_id,
            full_name=m.full_name or "",
            phone=m.phone,
            email=m.email,
            cccd=m.cccd,
            date_of_birth=m.date_of_birth,
            gender=m.gender,
            place_of_origin=m.place_of_origin,
            address=m.address,
            permanent_address=m.permanent_address,
            house_address=m.house_address,
            cccd_issue_date=m.cccd_issue_date,
            cccd_issue_place=m.cccd_issue_place,
            signature_image=m.signature_image,
            tax_code=getattr(m, "tax_code", None),
            invoice_symbol=getattr(m, "invoice_symbol", None),
            invoice_form=getattr(m, "invoice_form", None),
            first_declaration_date=getattr(m, "first_declaration_date", None),
            first_declaration_no=getattr(m, "first_declaration_no", None),
        )

    async def get_singleton(self) -> LandlordProfileEntity | None:
        """Profile for the current landlord scope.

        Method name kept for backward compatibility with existing handlers;
        no longer a global singleton — always scoped to current landlord.
        """
        scope = require_tenant_scope()
        if scope.landlord_account_id is None:
            return None
        result = await self._session.execute(
            select(LandlordProfileModel).where(
                LandlordProfileModel.landlord_account_id == scope.landlord_account_id
            )
        )
        m = result.scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def upsert(self, profile: LandlordProfileEntity) -> LandlordProfileEntity:
        scope = require_tenant_scope()
        landlord_id = profile.landlord_account_id or scope.require_landlord_scope()
        if not scope.can_mutate_landlord_data():
            from app.domain.exceptions import DomainError
            raise DomainError("Admin cannot mutate landlord profile without impersonating")

        result = await self._session.execute(
            select(LandlordProfileModel).where(
                LandlordProfileModel.landlord_account_id == landlord_id
            )
        )
        m = result.scalar_one_or_none()
        if m is None:
            m = LandlordProfileModel(landlord_account_id=landlord_id)
            self._session.add(m)
        m.full_name = profile.full_name
        if profile.phone is not None:
            m.phone = profile.phone
        if profile.email is not None:
            m.email = profile.email
        if profile.cccd is not None:
            m.cccd = profile.cccd
        if profile.date_of_birth is not None:
            m.date_of_birth = profile.date_of_birth
        if profile.gender is not None:
            m.gender = profile.gender
        if profile.place_of_origin is not None:
            m.place_of_origin = profile.place_of_origin
        if profile.address is not None:
            m.address = profile.address
        if profile.permanent_address is not None:
            m.permanent_address = profile.permanent_address
        if profile.house_address is not None:
            m.house_address = profile.house_address
        if profile.cccd_issue_date is not None:
            m.cccd_issue_date = profile.cccd_issue_date
        if profile.cccd_issue_place is not None:
            m.cccd_issue_place = profile.cccd_issue_place
        if profile.signature_image is not None:
            m.signature_image = profile.signature_image
        if profile.tax_code is not None:
            m.tax_code = profile.tax_code
        if profile.invoice_symbol is not None:
            m.invoice_symbol = profile.invoice_symbol
        if profile.invoice_form is not None:
            m.invoice_form = profile.invoice_form
        if profile.first_declaration_date is not None:
            m.first_declaration_date = profile.first_declaration_date
        if profile.first_declaration_no is not None:
            m.first_declaration_no = profile.first_declaration_no
        await self._session.flush()
        return self._to_entity(m)

    async def get_by_landlord_id(self, landlord_account_id: int) -> LandlordProfileEntity | None:
        """Admin helper: read any landlord's profile by ID, bypassing scope."""
        result = await self._session.execute(
            select(LandlordProfileModel).where(
                LandlordProfileModel.landlord_account_id == landlord_account_id
            )
        )
        m = result.scalar_one_or_none()
        return self._to_entity(m) if m else None
