"""Admin query: cross-landlord aggregate stats."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select

from app.application.unit_of_work import IUnitOfWork
from app.domain.value_objects.tenant_scope import ROLE_LANDLORD
from app.infrastructure.database.models.account import Account
from app.infrastructure.database.models.room import Room


@dataclass
class AdminStatsDTO:
    total_landlords: int
    total_landlords_active: int
    total_landlords_locked: int
    total_rooms: int
    total_rooms_occupied: int


class GetAdminStatsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self) -> AdminStatsDTO:
        session = self.uow.accounts.session  # type: ignore[attr-defined]

        ll_total = int((await session.execute(
            select(func.count(Account.account_id)).where(Account.role == ROLE_LANDLORD)
        )).scalar() or 0)
        ll_active = int((await session.execute(
            select(func.count(Account.account_id)).where(
                Account.role == ROLE_LANDLORD, Account.status == 1
            )
        )).scalar() or 0)
        ll_locked = ll_total - ll_active

        rooms_total = int((await session.execute(
            select(func.count(Room.room_id))
        )).scalar() or 0)
        rooms_occ = int((await session.execute(
            select(func.count(Room.room_id)).where(Room.status == 1)
        )).scalar() or 0)

        return AdminStatsDTO(
            total_landlords=ll_total,
            total_landlords_active=ll_active,
            total_landlords_locked=ll_locked,
            total_rooms=rooms_total,
            total_rooms_occupied=rooms_occ,
        )
