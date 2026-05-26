"""Admin query: list landlords + per-landlord summary stats."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select

from app.application.unit_of_work import IUnitOfWork
from app.domain.value_objects.tenant_scope import ROLE_LANDLORD
from app.infrastructure.database.models.landlord_profile import LandlordProfile
from app.infrastructure.database.models.room import Room


@dataclass
class LandlordSummaryDTO:
    account_id: int
    username: str
    full_name: str
    tax_code: str | None
    house_address: str | None
    status: int
    room_count: int
    occupied_rate: float
    created_date: object


@dataclass
class ListLandlordsQuery:
    search: str | None = None
    status: int | None = None
    page: int = 1
    page_size: int = 50


class ListLandlordsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, q: ListLandlordsQuery) -> tuple[list[LandlordSummaryDTO], int]:
        accounts, total = await self.uow.accounts.list_by_role(
            ROLE_LANDLORD,
            search=q.search,
            status=q.status,
            page=q.page,
            page_size=q.page_size,
        )
        if not accounts:
            return [], total

        # Access raw session via uow internals — admin query crosses tenant boundary
        session = self.uow.accounts.session  # type: ignore[attr-defined]
        ids = [a.account_id for a in accounts]

        # Profiles (1:1)
        prof_rows = (await session.execute(
            select(LandlordProfile).where(LandlordProfile.landlord_account_id.in_(ids))
        )).scalars().all()
        profiles = {p.landlord_account_id: p for p in prof_rows}

        # Room counts + occupied
        room_rows = (await session.execute(
            select(
                Room.landlord_account_id,
                func.count(Room.room_id),
                func.sum(func.coalesce((Room.status == 1).cast(__import__("sqlalchemy").Integer), 0)),
            ).where(Room.landlord_account_id.in_(ids))
             .group_by(Room.landlord_account_id)
        )).all()
        room_stats = {row[0]: (int(row[1] or 0), int(row[2] or 0)) for row in room_rows}

        out: list[LandlordSummaryDTO] = []
        for a in accounts:
            rc, occ = room_stats.get(a.account_id, (0, 0))
            occupied_rate = (occ / rc) if rc > 0 else 0.0
            prof = profiles.get(a.account_id)
            out.append(LandlordSummaryDTO(
                account_id=a.account_id,
                username=a.username,
                full_name=a.full_name,
                tax_code=prof.tax_code if prof else None,
                house_address=prof.house_address if prof else None,
                status=a.status,
                room_count=rc,
                occupied_rate=occupied_rate,
                created_date=a.created_date,
            ))
        return out, total
