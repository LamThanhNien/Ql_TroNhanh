"""
Integration tests for /api/v1/landlord-profile endpoints.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account, LandlordProfile


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# GET /api/v1/landlord-profile
# ---------------------------------------------------------------------------

class TestGetLandlordProfile:
    async def test_get_profile_empty(
        self, client: AsyncClient, landlord_token: str,
    ):
        """When no profile exists, data should be null."""
        resp = await client.get(
            "/api/v1/landlord-profile", headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"] is None

    async def test_get_profile_exists(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str,
    ):
        profile = LandlordProfile(
            full_name="Tran Van Chu",
            cccd="111222333444",
            cccd_issue_date="15/06/2020",
            cccd_issue_place="CA TP.HCM",
            address="123 Owner St",
            permanent_address="123 Owner St",
            date_of_birth="01/01/1980",
            gender="Nam",
            place_of_origin="Ha Noi",
            phone="0912345678",
            email="landlord@test.com",
            house_address="789 Property Ave",
        )
        db.add(profile)
        await db.flush()

        resp = await client.get(
            "/api/v1/landlord-profile", headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["full_name"] == "Tran Van Chu"
        assert data["cccd"] == "111222333444"
        assert data["cccd_issue_date"] == "15/06/2020"
        assert data["cccd_issue_place"] == "CA TP.HCM"
        assert data["date_of_birth"] == "01/01/1980"
        assert data["gender"] == "Nam"
        assert data["place_of_origin"] == "Ha Noi"
        assert data["permanent_address"] == "123 Owner St"
        assert data["phone"] == "0912345678"
        assert data["email"] == "landlord@test.com"
        assert data["house_address"] == "789 Property Ave"

    async def test_get_profile_admin(
        self, client: AsyncClient, admin_token: str,
    ):
        """Admin can also read the profile (get_current_user, no role check)."""
        resp = await client.get(
            "/api/v1/landlord-profile", headers=_auth(admin_token),
        )
        assert resp.status_code == 200

    async def test_get_profile_tenant(
        self, client: AsyncClient, tenant_token: str,
    ):
        """Tenant (role=2) cannot read the profile — GET requires role 0 or 1."""
        resp = await client.get(
            "/api/v1/landlord-profile", headers=_auth(tenant_token),
        )
        assert resp.status_code == 403

    async def test_get_profile_unauthenticated(self, client: AsyncClient):
        resp = await client.get("/api/v1/landlord-profile")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# PUT /api/v1/landlord-profile
# ---------------------------------------------------------------------------

class TestUpdateLandlordProfile:
    async def test_create_profile_on_first_update(
        self, client: AsyncClient, landlord_token: str,
    ):
        """PUT creates the profile if none exists."""
        resp = await client.put(
            "/api/v1/landlord-profile?full_name=Nguyen Chu Nha&cccd=555666777888",
            headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        data = body["data"]
        assert data["full_name"] == "Nguyen Chu Nha"
        assert data["cccd"] == "555666777888"

    async def test_update_existing_profile(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str,
    ):
        profile = LandlordProfile(
            full_name="Old Name",
            phone="0900000000",
        )
        db.add(profile)
        await db.flush()

        resp = await client.put(
            "/api/v1/landlord-profile?full_name=New Name&phone=0911111111&email=new@test.com",
            headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["full_name"] == "New Name"
        assert data["phone"] == "0911111111"
        assert data["email"] == "new@test.com"

    async def test_update_partial_fields(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str,
    ):
        profile = LandlordProfile(
            full_name="Keep This",
            cccd="999999999999",
            phone="0900000000",
        )
        db.add(profile)
        await db.flush()

        # Only update phone
        resp = await client.put(
            "/api/v1/landlord-profile?phone=0922222222",
            headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["full_name"] == "Keep This"  # unchanged
        assert data["cccd"] == "999999999999"  # unchanged
        assert data["phone"] == "0922222222"  # updated

    async def test_update_profile_admin(
        self, client: AsyncClient, admin_token: str,
    ):
        """Admin (role=0) can update the profile."""
        resp = await client.put(
            "/api/v1/landlord-profile?full_name=Admin Updated",
            headers=_auth(admin_token),
        )
        assert resp.status_code == 200

    async def test_update_profile_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str,
    ):
        """Tenant (role=2) cannot update the profile."""
        resp = await client.put(
            "/api/v1/landlord-profile?full_name=Hacker",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 403

    async def test_update_profile_unauthenticated(self, client: AsyncClient):
        resp = await client.put(
            "/api/v1/landlord-profile?full_name=Anonymous",
        )
        assert resp.status_code == 401

    async def test_update_all_fields(
        self, client: AsyncClient, landlord_token: str,
    ):
        resp = await client.put(
            "/api/v1/landlord-profile"
            "?full_name=Full+Name"
            "&cccd=123456789012"
            "&cccd_issue_date=01/01/2020"
            "&cccd_issue_place=CA+Ha+Noi"
            "&date_of_birth=02/03/1985"
            "&gender=Nam"
            "&place_of_origin=Nam+Dinh"
            "&permanent_address=100+ABC+Street"
            "&phone=0933333333"
            "&email=full@test.com"
            "&house_address=200+XYZ+Road",
            headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["full_name"] == "Full Name"
        assert data["cccd"] == "123456789012"
        assert data["cccd_issue_date"] == "01/01/2020"
        assert data["cccd_issue_place"] == "CA Ha Noi"
        assert data["date_of_birth"] == "02/03/1985"
        assert data["gender"] == "Nam"
        assert data["place_of_origin"] == "Nam Dinh"
        assert data["permanent_address"] == "100 ABC Street"
        assert data["address"] == "100 ABC Street"
        assert data["phone"] == "0933333333"
        assert data["email"] == "full@test.com"
        assert data["house_address"] == "200 XYZ Road"
