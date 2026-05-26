"""
Integration tests for /api/v1/accounts/* endpoints (admin-only).
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account, LandlordProfile


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# POST /api/v1/accounts  (Admin only)
# ---------------------------------------------------------------------------

class TestCreateAccount:
    async def test_create_account_success(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "newuser",
                "full_name": "New User",
                "role": 2,
                "phone": "0901234567",
                "email": "new@example.com",
                "cccd": "012345678901",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        data = body["data"]
        assert data["username"] == "newuser"
        assert data["full_name"] == "New User"
        assert data["role"] == 2
        assert data["phone"] == "0901234567"
        assert data["email"] == "new@example.com"
        assert data["cccd"] == "012345678901"
        assert data["status"] == 1  # active by default

    async def test_create_landlord_account(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "landlord_new",
                "full_name": "Landlord New",
                "role": 1,
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["role"] == 1
        assert data["username"] == "landlord_new"
        assert data["must_change_password"] == 0

    async def test_create_second_landlord_account_fails(
        self, client: AsyncClient, admin_token: str
    ):
        first = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "landlord_first",
                "full_name": "Landlord First",
                "role": 1,
            },
        )
        assert first.status_code == 200

        second = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "landlord_second",
                "full_name": "Landlord Second",
                "role": 1,
            },
        )
        assert second.status_code == 400
        assert "chỉ được phép có 1 chủ trọ" in second.json()["detail"].lower()

    async def test_create_landlord_syncs_singleton_profile(
        self, client: AsyncClient, admin_token: str, db: AsyncSession
    ):
        response = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "landlord_profile",
                "password": "manual-pass",
                "full_name": "Landlord Profile",
                "role": 1,
                "phone": "0901234567",
                "email": "landlord@test.com",
                "cccd": "012345678901",
                "date_of_birth": "01/02/1985",
                "gender": "Nam",
                "place_of_origin": "Ha Noi",
                "permanent_address": "123 Pho Hue",
            },
        )
        assert response.status_code == 200

        profile = (
            await db.execute(select(LandlordProfile).limit(1))
        ).scalar_one()
        assert profile.full_name == "Landlord Profile"
        assert profile.phone == "0901234567"
        assert profile.email == "landlord@test.com"
        assert profile.cccd == "012345678901"
        assert profile.date_of_birth == "01/02/1985"
        assert profile.gender == "Nam"
        assert profile.place_of_origin == "Ha Noi"
        assert profile.permanent_address == "123 Pho Hue"
        assert profile.address == "123 Pho Hue"

    async def test_create_account_minimal_fields(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "minimal_user",
                "full_name": "Minimal User",
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["username"] == "minimal_user"
        assert data["role"] == 2  # default role

    async def test_create_account_duplicate_username(
        self, client: AsyncClient, admin_token: str
    ):
        # Create first account
        await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "dupuser", "full_name": "First"},
        )
        # Attempt duplicate
        response = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "dupuser", "full_name": "Second"},
        )
        assert response.status_code == 400

    async def test_create_account_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.post(
            "/api/v1/accounts",
            headers=_auth(landlord_token),
            json={"username": "x", "full_name": "X"},
        )
        assert response.status_code == 403

    async def test_create_account_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.post(
            "/api/v1/accounts",
            headers=_auth(tenant_token),
            json={"username": "x", "full_name": "X"},
        )
        assert response.status_code == 403

    async def test_create_account_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/accounts",
            json={"username": "x", "full_name": "X"},
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/accounts  (Admin only)
# ---------------------------------------------------------------------------

class TestListAccounts:
    async def test_list_accounts_admin(
        self, client: AsyncClient, admin_token: str
    ):
        # Create a few accounts first
        for i in range(3):
            await client.post(
                "/api/v1/accounts",
                headers=_auth(admin_token),
                json={"username": f"listuser{i}", "full_name": f"List User {i}"},
            )

        response = await client.get("/api/v1/accounts", headers=_auth(admin_token))
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        # Should include the admin + 3 created accounts = 4 total
        assert len(body["data"]) >= 3

    async def test_list_accounts_pagination(
        self, client: AsyncClient, admin_token: str
    ):
        for i in range(5):
            await client.post(
                "/api/v1/accounts",
                headers=_auth(admin_token),
                json={"username": f"pageuser{i}", "full_name": f"Page User {i}"},
            )

        response = await client.get(
            "/api/v1/accounts?page=1&page_size=2", headers=_auth(admin_token)
        )
        body = response.json()
        assert len(body["data"]) == 2
        assert body["pagination"]["total_items"] >= 5
        assert body["pagination"]["page"] == 1
        assert body["pagination"]["page_size"] == 2

    async def test_list_accounts_filter_by_role(
        self, client: AsyncClient, admin_token: str
    ):
        await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "rolefilter_ll", "full_name": "LL", "role": 1},
        )
        await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "rolefilter_tn", "full_name": "TN", "role": 2},
        )

        response = await client.get(
            "/api/v1/accounts?role=1", headers=_auth(admin_token)
        )
        body = response.json()
        assert body["success"] is True
        # All returned accounts should be landlords (role=1)
        # Note: the landlord_user fixture also has role=1
        assert all(a["role"] == 1 for a in body["data"])

    async def test_list_accounts_search(
        self, client: AsyncClient, admin_token: str
    ):
        await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "searchable_xyz", "full_name": "Searchable XYZ"},
        )

        response = await client.get(
            "/api/v1/accounts?search=searchable_xyz", headers=_auth(admin_token)
        )
        body = response.json()
        assert body["success"] is True
        assert len(body["data"]) >= 1
        assert any(a["username"] == "searchable_xyz" for a in body["data"])

    async def test_list_accounts_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get("/api/v1/accounts", headers=_auth(landlord_token))
        assert response.status_code == 403

    async def test_list_accounts_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get("/api/v1/accounts", headers=_auth(tenant_token))
        assert response.status_code == 403

    async def test_list_accounts_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/accounts")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/accounts/{account_id}  (Admin only)
# ---------------------------------------------------------------------------

class TestGetAccount:
    async def test_get_account_success(
        self, client: AsyncClient, admin_token: str
    ):
        # Create an account first
        create_resp = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "getme", "full_name": "Get Me"},
        )
        account_id = create_resp.json()["data"]["account_id"]

        response = await client.get(
            f"/api/v1/accounts/{account_id}", headers=_auth(admin_token)
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["username"] == "getme"
        assert data["full_name"] == "Get Me"

    async def test_get_account_not_found(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.get(
            "/api/v1/accounts/99999", headers=_auth(admin_token)
        )
        assert response.status_code == 404

    async def test_get_account_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/accounts/1", headers=_auth(landlord_token)
        )
        assert response.status_code == 403

    async def test_get_account_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/accounts/1")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PUT /api/v1/accounts/{account_id}  (Admin only)
# ---------------------------------------------------------------------------

class TestUpdateAccount:
    async def test_update_account_full_name(
        self, client: AsyncClient, admin_token: str
    ):
        create_resp = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "updateme", "full_name": "Before Update"},
        )
        account_id = create_resp.json()["data"]["account_id"]

        response = await client.put(
            f"/api/v1/accounts/{account_id}",
            headers=_auth(admin_token),
            json={"full_name": "After Update"},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["full_name"] == "After Update"

    async def test_update_account_multiple_fields(
        self, client: AsyncClient, admin_token: str
    ):
        create_resp = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "multiupdate", "full_name": "Multi"},
        )
        account_id = create_resp.json()["data"]["account_id"]

        response = await client.put(
            f"/api/v1/accounts/{account_id}",
            headers=_auth(admin_token),
            json={
                "full_name": "Updated Multi",
                "phone": "0909999888",
                "email": "updated@example.com",
                "cccd": "999888777666",
                "role": 1,
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["full_name"] == "Updated Multi"
        assert data["phone"] == "0909999888"
        assert data["email"] == "updated@example.com"
        assert data["cccd"] == "999888777666"
        assert data["role"] == 1

    async def test_update_account_to_second_landlord_fails(
        self, client: AsyncClient, admin_token: str
    ):
        landlord = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "only_landlord",
                "full_name": "Only Landlord",
                "role": 1,
            },
        )
        assert landlord.status_code == 200

        tenant = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "future_landlord",
                "full_name": "Future Landlord",
                "role": 2,
            },
        )
        assert tenant.status_code == 200
        tenant_id = tenant.json()["data"]["account_id"]

        response = await client.put(
            f"/api/v1/accounts/{tenant_id}",
            headers=_auth(admin_token),
            json={"role": 1},
        )
        assert response.status_code == 400
        assert "chỉ được phép có 1 chủ trọ" in response.json()["detail"].lower()

    async def test_update_landlord_syncs_singleton_profile(
        self, client: AsyncClient, admin_token: str, db: AsyncSession
    ):
        landlord = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={
                "username": "landlord_sync",
                "password": "manual-pass",
                "full_name": "Landlord Sync",
                "role": 1,
                "phone": "0900000001",
            },
        )
        assert landlord.status_code == 200
        landlord_id = landlord.json()["data"]["account_id"]

        response = await client.put(
            f"/api/v1/accounts/{landlord_id}",
            headers=_auth(admin_token),
            json={
                "full_name": "Landlord Updated",
                "phone": "0901111222",
                "email": "updated@test.com",
                "cccd": "999888777666",
                "date_of_birth": "03/04/1988",
                "gender": "Nu",
                "place_of_origin": "Da Nang",
                "permanent_address": "456 Tran Hung Dao",
            },
        )
        assert response.status_code == 200

        profile = (
            await db.execute(select(LandlordProfile).limit(1))
        ).scalar_one()
        assert profile.full_name == "Landlord Updated"
        assert profile.phone == "0901111222"
        assert profile.email == "updated@test.com"
        assert profile.cccd == "999888777666"
        assert profile.date_of_birth == "03/04/1988"
        assert profile.gender == "Nu"
        assert profile.place_of_origin == "Da Nang"
        assert profile.permanent_address == "456 Tran Hung Dao"

    async def test_update_account_not_found(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.put(
            "/api/v1/accounts/99999",
            headers=_auth(admin_token),
            json={"full_name": "Ghost"},
        )
        assert response.status_code == 404

    async def test_update_account_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.put(
            "/api/v1/accounts/1",
            headers=_auth(tenant_token),
            json={"full_name": "Nope"},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /api/v1/accounts/{account_id}/status  (Admin only)
# ---------------------------------------------------------------------------

class TestUpdateAccountStatus:
    async def test_deactivate_account(
        self, client: AsyncClient, admin_token: str
    ):
        create_resp = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "deactivateme", "full_name": "Deactivate Me"},
        )
        account_id = create_resp.json()["data"]["account_id"]

        response = await client.patch(
            f"/api/v1/accounts/{account_id}/status",
            headers=_auth(admin_token),
            json={"status": 0},
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_activate_account(
        self, client: AsyncClient, admin_token: str
    ):
        create_resp = await client.post(
            "/api/v1/accounts",
            headers=_auth(admin_token),
            json={"username": "activateme", "full_name": "Activate Me"},
        )
        account_id = create_resp.json()["data"]["account_id"]

        # Deactivate first
        await client.patch(
            f"/api/v1/accounts/{account_id}/status",
            headers=_auth(admin_token),
            json={"status": 0},
        )
        # Re-activate
        response = await client.patch(
            f"/api/v1/accounts/{account_id}/status",
            headers=_auth(admin_token),
            json={"status": 1},
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_update_status_not_found(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.patch(
            "/api/v1/accounts/99999/status",
            headers=_auth(admin_token),
            json={"status": 0},
        )
        assert response.status_code == 404

    async def test_update_status_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.patch(
            "/api/v1/accounts/1/status",
            headers=_auth(landlord_token),
            json={"status": 0},
        )
        assert response.status_code == 403

    async def test_update_status_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.patch(
            "/api/v1/accounts/1/status",
            headers=_auth(tenant_token),
            json={"status": 0},
        )
        assert response.status_code == 403
