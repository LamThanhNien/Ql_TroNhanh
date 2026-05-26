"""Integration test — admin router (create landlord, impersonate, audit)."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


class TestAdminCreateLandlord:
    async def test_admin_creates_landlord(
        self, client: AsyncClient, admin_token: str
    ):
        resp = await client.post(
            "/api/v1/admin/landlords",
            json={
                "username": "landlord_x",
                "full_name": "Test X",
                "tax_code": "1234567890",
                "house_address": "1 Test St",
                "email": "x@test.vn",
            },
            headers=_auth(admin_token),
        )
        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["username"] == "landlord_x"
        assert len(data["temp_password"]) >= 8
        assert data["must_change_on_first_login"] is True

    async def test_landlord_cannot_create_landlord(
        self, client: AsyncClient, landlord_token: str
    ):
        resp = await client.post(
            "/api/v1/admin/landlords",
            json={
                "username": "landlord_y",
                "full_name": "Test Y",
                "tax_code": "1234567891",
                "house_address": "2 Test St",
            },
            headers=_auth(landlord_token),
        )
        assert resp.status_code == 403

    async def test_create_landlord_duplicate_username(
        self, client: AsyncClient, admin_token: str
    ):
        # First create
        await client.post(
            "/api/v1/admin/landlords",
            json={
                "username": "landlord_dup",
                "full_name": "A",
                "tax_code": "1",
                "house_address": "a",
            },
            headers=_auth(admin_token),
        )
        # Duplicate
        resp = await client.post(
            "/api/v1/admin/landlords",
            json={
                "username": "landlord_dup",
                "full_name": "B",
                "tax_code": "2",
                "house_address": "b",
            },
            headers=_auth(admin_token),
        )
        assert resp.status_code in (400, 409, 422)


class TestAdminImpersonate:
    async def test_impersonate_landlord_returns_new_token(
        self, client: AsyncClient, admin_token: str
    ):
        # Create landlord
        created = (await client.post(
            "/api/v1/admin/landlords",
            json={
                "username": "ll_imp",
                "full_name": "Imp Test",
                "tax_code": "9999",
                "house_address": "x",
            },
            headers=_auth(admin_token),
        )).json()
        landlord_id = created["account_id"]

        resp = await client.post(
            f"/api/v1/admin/impersonate/{landlord_id}",
            headers=_auth(admin_token),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["impersonate_landlord_id"] == landlord_id
        assert data["impersonate_session_id"].startswith("imp_")

    async def test_landlord_cannot_impersonate(
        self, client: AsyncClient, landlord_token: str
    ):
        resp = await client.post(
            "/api/v1/admin/impersonate/999",
            headers=_auth(landlord_token),
        )
        assert resp.status_code == 403


class TestAdminListLandlords:
    async def test_list_returns_seeded_landlords(
        self, client: AsyncClient, admin_token: str
    ):
        # Seed 2 landlords
        for u in ("ll_list_1", "ll_list_2"):
            await client.post(
                "/api/v1/admin/landlords",
                json={
                    "username": u, "full_name": u, "tax_code": "1",
                    "house_address": "a",
                },
                headers=_auth(admin_token),
            )
        resp = await client.get("/api/v1/admin/landlords", headers=_auth(admin_token))
        assert resp.status_code == 200
        data = resp.json()
        usernames = [it["username"] for it in data["items"]]
        assert "ll_list_1" in usernames
        assert "ll_list_2" in usernames


class TestAdminStats:
    async def test_stats_returns_aggregates(
        self, client: AsyncClient, admin_token: str
    ):
        resp = await client.get("/api/v1/admin/stats", headers=_auth(admin_token))
        assert resp.status_code == 200
        data = resp.json()
        assert "total_landlords" in data
        assert "total_rooms" in data


class TestAdminLockLandlord:
    async def test_lock_landlord(self, client: AsyncClient, admin_token: str):
        created = (await client.post(
            "/api/v1/admin/landlords",
            json={
                "username": "ll_lock",
                "full_name": "Lock Test",
                "tax_code": "5",
                "house_address": "y",
            },
            headers=_auth(admin_token),
        )).json()
        landlord_id = created["account_id"]

        resp = await client.patch(
            f"/api/v1/admin/landlords/{landlord_id}/lock",
            json={"locked": True, "reason": "test"},
            headers=_auth(admin_token),
        )
        assert resp.status_code == 204
