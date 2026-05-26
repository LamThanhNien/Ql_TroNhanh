"""Admin query: detail view of one landlord (cross-tenant read)."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select

from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError
from app.domain.value_objects.tenant_scope import ROLE_LANDLORD
from app.infrastructure.database.models.contract import Contract
from app.infrastructure.database.models.landlord_profile import LandlordProfile
from app.infrastructure.database.models.room import Room


@dataclass
class LandlordDetailsDTO:
    account_id: int
    username: str
    full_name: str
    tax_code: str | None
    house_address: str | None
    phone: str | None
    email: str | None
    status: int
    rooms_total: int
    rooms_occupied: int
    contracts_active: int
    created_date: object


class GetLandlordDetailsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, landlord_account_id: int) -> LandlordDetailsDTO:
        account = await self.uow.accounts.get(landlord_account_id)
        if account is None or account.role != ROLE_LANDLORD:
            raise NotFoundError("Landlord", landlord_account_id)

        session = self.uow.accounts.session  # type: ignore[attr-defined]

        profile = (await session.execute(
            select(LandlordProfile).where(
                LandlordProfile.landlord_account_id == landlord_account_id
            )
        )).scalar_one_or_none()

        rooms_total = int((await session.execute(
            select(func.count(Room.room_id)).where(Room.landlord_account_id == landlord_account_id)
        )).scalar() or 0)
        rooms_occupied = int((await session.execute(
            select(func.count(Room.room_id)).where(
                Room.landlord_account_id == landlord_account_id,
                Room.status == 1,
            )
        )).scalar() or 0)
        contracts_active = int((await session.execute(
            select(func.count(Contract.contract_id)).where(
                Contract.landlord_account_id == landlord_account_id,
                Contract.status == 2,
            )
        )).scalar() or 0)

        return LandlordDetailsDTO(
            account_id=account.account_id,
            username=account.username,
            full_name=account.full_name,
            tax_code=profile.tax_code if profile else None,
            house_address=profile.house_address if profile else None,
            phone=account.phone or (profile.phone if profile else None),
            email=account.email or (profile.email if profile else None),
            status=account.status,
            rooms_total=rooms_total,
            rooms_occupied=rooms_occupied,
            contracts_active=contracts_active,
            created_date=account.created_date,
        )
