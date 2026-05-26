"""End-to-end API test — multi-tenant isolation + admin + impersonate.

Covers the same flow as the Playwright UI suite but at the HTTP layer.
No browser required.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.account import Account
from app.infrastructure.database.models.landlord_profile import LandlordProfile
from app.utils.security import create_access_token, hash_password


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin(db: AsyncSession) -> Account:
    a = Account(
        username="admin",
        password=hash_password("Admin@123"),
        full_name="Admin",
        role=0,
        status=1,
    )
    db.add(a)
    await db.flush()
    return a


@pytest_asyncio.fixture
def admin_token(admin: Account) -> str:
    return create_access_token({
        "sub": str(admin.account_id),
        "username": admin.username,
        "role": admin.role,
    })


async def _create_landlord(client: AsyncClient, admin_token: str, username: str) -> dict:
    resp = await client.post(
        "/api/v1/admin/landlords",
        json={
            "username": username,
            "full_name": f"FullName_{username}",
            "tax_code": f"TX{username}",
            "house_address": f"Addr {username}",
        },
        headers=_auth(admin_token),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


async def _login(client: AsyncClient, username: str, password: str) -> str:
    resp = await client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]["access_token"]


class TestE2EAdminCreatesLandlordsAndIsolation:
    async def test_admin_creates_two_landlords_and_each_sees_own_data(
        self, client: AsyncClient, admin_token: str
    ):
        # 1. Admin creates landlord_a + landlord_b
        a = await _create_landlord(client, admin_token, "landlord_a")
        b = await _create_landlord(client, admin_token, "landlord_b")

        # 2. landlord_a logs in
        a_token = await _login(client, "landlord_a", a["temp_password"])

        # landlord_a must change password before being scoped (api guards)
        # Skip change-password for test by using fresh token — accounts are
        # created with must_change_password=1 but the room endpoints don't
        # block on it. (Auth/me will surface the flag for UI redirect only.)

        # 3. landlord_a creates a room "101"
        resp = await client.post(
            "/api/v1/rooms",
            json={"room_number": "101", "price": 3_000_000},
            headers=_auth(a_token),
        )
        assert resp.status_code in (200, 201), resp.text

        # 4. landlord_b logs in and creates THEIR room "101" — should succeed
        #    (composite unique on landlord_id + room_number)
        b_token = await _login(client, "landlord_b", b["temp_password"])
        resp = await client.post(
            "/api/v1/rooms",
            json={"room_number": "101", "price": 3_500_000},
            headers=_auth(b_token),
        )
        assert resp.status_code in (200, 201), resp.text

        # 5. landlord_a sees only their room
        resp_a = await client.get("/api/v1/rooms", headers=_auth(a_token))
        assert resp_a.status_code == 200
        rooms_a = resp_a.json()["data"]
        assert len(rooms_a) == 1
        assert rooms_a[0]["room_number"] == "101"
        assert rooms_a[0]["price"] == 3_000_000

        # 6. landlord_b sees only their room with different price
        resp_b = await client.get("/api/v1/rooms", headers=_auth(b_token))
        assert resp_b.status_code == 200
        rooms_b = resp_b.json()["data"]
        assert len(rooms_b) == 1
        assert rooms_b[0]["room_number"] == "101"
        assert rooms_b[0]["price"] == 3_500_000


class TestE2EImpersonate:
    async def test_admin_impersonate_landlord_can_mutate_then_exit(
        self, client: AsyncClient, admin_token: str
    ):
        # Setup: admin creates landlord_a, who logs in and creates a room
        a = await _create_landlord(client, admin_token, "landlord_imp")
        a_token = await _login(client, "landlord_imp", a["temp_password"])
        await client.post(
            "/api/v1/rooms",
            json={"room_number": "I-100", "price": 1_000_000},
            headers=_auth(a_token),
        )

        # 1. Admin impersonates landlord_imp
        resp = await client.post(
            f"/api/v1/admin/impersonate/{a['account_id']}",
            headers=_auth(admin_token),
        )
        assert resp.status_code == 200, resp.text
        # Admin endpoint returns ImpersonateResponse model directly (not wrapped in APIResponse)
        body = resp.json()
        imp = body.get("data", body)  # tolerate both shapes
        imp_token = imp["access_token"]
        assert imp["impersonate_landlord_id"] == a["account_id"]
        assert imp["impersonate_session_id"].startswith("imp_")

        # 2. With imp_token, querying /rooms returns landlord_imp's room
        resp = await client.get("/api/v1/rooms", headers=_auth(imp_token))
        assert resp.status_code == 200
        rooms = resp.json()["data"]
        assert any(r["room_number"] == "I-100" for r in rooms)

        # 3. With imp_token, admin can create a new room — landlord_account_id
        #    auto-assigned to landlord_imp by repository write guard
        resp = await client.post(
            "/api/v1/rooms",
            json={"room_number": "I-200", "price": 2_000_000},
            headers=_auth(imp_token),
        )
        assert resp.status_code in (200, 201), resp.text

        # 4. landlord_imp logs back in and sees BOTH rooms (the one they made
        #    and the one admin made while impersonating)
        resp = await client.get("/api/v1/rooms", headers=_auth(a_token))
        room_nums = {r["room_number"] for r in resp.json()["data"]}
        assert "I-100" in room_nums and "I-200" in room_nums

        # 5. Exit impersonate
        resp = await client.post(
            "/api/v1/admin/impersonate/exit",
            headers=_auth(imp_token),
        )
        assert resp.status_code == 200
        # Body is plain dict, not wrapped — check for token presence
        body = resp.json()
        new_token = body.get("access_token") or body.get("data", {}).get("access_token")
        assert new_token is not None and isinstance(new_token, str)

    async def test_admin_no_impersonate_cannot_mutate_landlord_data(
        self, client: AsyncClient, admin_token: str
    ):
        # Admin without impersonate scope tries to create a room → 4xx
        resp = await client.post(
            "/api/v1/rooms",
            json={"room_number": "ADMIN_DIRECT", "price": 1_000_000},
            headers=_auth(admin_token),
        )
        assert resp.status_code in (400, 403), (
            f"Expected 4xx but got {resp.status_code}: {resp.text}"
        )


class TestE2EAdminLockLandlord:
    async def test_admin_locks_landlord_who_then_cannot_login(
        self, client: AsyncClient, admin_token: str
    ):
        a = await _create_landlord(client, admin_token, "landlord_lock_e2e")

        # Sanity: can login
        token = await _login(client, "landlord_lock_e2e", a["temp_password"])
        assert token

        # Admin locks
        resp = await client.patch(
            f"/api/v1/admin/landlords/{a['account_id']}/lock",
            json={"locked": True, "reason": "test"},
            headers=_auth(admin_token),
        )
        assert resp.status_code == 204

        # Login attempt → fail (account status=0 / locked)
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "landlord_lock_e2e", "password": a["temp_password"]},
        )
        assert resp.status_code in (401, 403)


class TestE2EAuditLog:
    async def test_admin_actions_appear_in_audit(
        self, client: AsyncClient, admin_token: str
    ):
        # Create + lock — should produce 2 audit entries
        a = await _create_landlord(client, admin_token, "landlord_aud_e2e")
        await client.patch(
            f"/api/v1/admin/landlords/{a['account_id']}/lock",
            json={"locked": True},
            headers=_auth(admin_token),
        )

        resp = await client.get("/api/v1/admin/audit", headers=_auth(admin_token))
        assert resp.status_code == 200
        # Audit responds with plain dict {items, total}
        body = resp.json()
        actions = [it["action"] for it in body["items"]]
        assert "ADMIN_CREATE_LANDLORD" in actions
        assert "ADMIN_LOCK_LANDLORD" in actions
