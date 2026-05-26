"""Integration test — Room tenant scoping end-to-end via repository layer.

Validates Phase 1.4 acceptance:
- 2 landlords can each own a room with the SAME number (composite unique).
- Landlord A list/get sees only A's rooms.
- Landlord B list/get sees only B's rooms.
- Admin (no impersonate) reads cross-landlord but cannot write.
- Admin impersonating B can mutate B's room.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.room import Room as RoomEntity
from app.domain.exceptions import DomainError
from app.domain.value_objects.tenant_scope import (
    ROLE_ADMIN,
    ROLE_LANDLORD,
    TenantScope,
)
from app.models.account import Account
from app.utils.security import hash_password
from app.utils.tenant_context import tenant_scope_ctx


@pytest_asyncio.fixture
async def two_landlords(db: AsyncSession) -> tuple[Account, Account]:
    landlord_a = Account(
        username="landlord_a",
        password=hash_password("Landlord@123"),
        full_name="Landlord A",
        role=1,
        status=1,
    )
    landlord_b = Account(
        username="landlord_b",
        password=hash_password("Landlord@123"),
        full_name="Landlord B",
        role=1,
        status=1,
    )
    db.add_all([landlord_a, landlord_b])
    await db.flush()
    return landlord_a, landlord_b


def _scope_landlord(account_id: int) -> TenantScope:
    return TenantScope(
        actor_account_id=account_id,
        role=ROLE_LANDLORD,
        landlord_account_id=account_id,
    )


def _scope_admin(impersonate: int | None = None) -> TenantScope:
    return TenantScope(
        actor_account_id=1,
        role=ROLE_ADMIN,
        landlord_account_id=impersonate,
        is_impersonating=impersonate is not None,
        impersonate_session_id="test_sess" if impersonate else None,
    )


class TestRoomTenantScoping:
    async def test_two_landlords_can_have_same_room_number(
        self, uow: IUnitOfWork, two_landlords
    ):
        a, b = two_landlords

        with tenant_scope_ctx(_scope_landlord(a.account_id)):
            await uow.rooms.add(RoomEntity(
                room_id=None, room_number="101", price=3_000_000.0
            ))
            await uow.commit()

        with tenant_scope_ctx(_scope_landlord(b.account_id)):
            await uow.rooms.add(RoomEntity(
                room_id=None, room_number="101", price=3_500_000.0
            ))
            await uow.commit()

        with tenant_scope_ctx(_scope_landlord(a.account_id)):
            a_rooms, total_a = await uow.rooms.list()
        with tenant_scope_ctx(_scope_landlord(b.account_id)):
            b_rooms, total_b = await uow.rooms.list()

        assert total_a == 1 and a_rooms[0].price == 3_000_000.0
        assert total_b == 1 and b_rooms[0].price == 3_500_000.0

    async def test_landlord_a_cannot_see_landlord_b_room(
        self, uow: IUnitOfWork, two_landlords
    ):
        a, b = two_landlords

        with tenant_scope_ctx(_scope_landlord(b.account_id)):
            b_room = await uow.rooms.add(RoomEntity(
                room_id=None, room_number="999", price=5_000_000.0
            ))
            await uow.commit()

        with tenant_scope_ctx(_scope_landlord(a.account_id)):
            stolen = await uow.rooms.get(b_room.room_id)
            assert stolen is None

    async def test_admin_no_impersonate_reads_all(
        self, uow: IUnitOfWork, two_landlords
    ):
        a, b = two_landlords
        with tenant_scope_ctx(_scope_landlord(a.account_id)):
            await uow.rooms.add(RoomEntity(room_id=None, room_number="A1", price=1.0))
            await uow.commit()
        with tenant_scope_ctx(_scope_landlord(b.account_id)):
            await uow.rooms.add(RoomEntity(room_id=None, room_number="B1", price=2.0))
            await uow.commit()

        with tenant_scope_ctx(_scope_admin()):
            rooms, total = await uow.rooms.list()
        assert total == 2

    async def test_admin_no_impersonate_cannot_create(
        self, uow: IUnitOfWork, two_landlords
    ):
        with tenant_scope_ctx(_scope_admin()):
            with pytest.raises(DomainError):
                await uow.rooms.add(RoomEntity(
                    room_id=None, room_number="X", price=1.0
                ))

    async def test_admin_impersonating_can_create_for_target(
        self, uow: IUnitOfWork, two_landlords
    ):
        a, _ = two_landlords
        with tenant_scope_ctx(_scope_admin(impersonate=a.account_id)):
            saved = await uow.rooms.add(RoomEntity(
                room_id=None, room_number="ADMIN_MADE", price=2.0
            ))
            await uow.commit()
        assert saved.landlord_account_id == a.account_id

        with tenant_scope_ctx(_scope_landlord(a.account_id)):
            visible = await uow.rooms.find_by_number("ADMIN_MADE")
        assert visible is not None
