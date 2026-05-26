"""
Integration tests for /api/v1/config endpoints (admin-only).
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# GET /api/v1/config  (Admin only)
# ---------------------------------------------------------------------------

class TestGetConfig:
    async def test_get_config_initially_null(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.get("/api/v1/config", headers=_auth(admin_token))
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        # Config may be null if never set
        assert body["data"] is None

    async def test_get_config_after_update(
        self, client: AsyncClient, admin_token: str
    ):
        # First update config
        await client.put(
            "/api/v1/config",
            headers=_auth(admin_token),
            json={
                "website_name": "Test Tro",
                "contact_phone": "0901234567",
            },
        )

        response = await client.get("/api/v1/config", headers=_auth(admin_token))
        assert response.status_code == 200
        data = response.json()["data"]
        assert data is not None
        assert data["website_name"] == "Test Tro"
        assert data["contact_phone"] == "0901234567"

    async def test_get_config_landlord_allowed(
        self, client: AsyncClient, landlord_token: str
    ):
        # Landlords can READ config (bank/payment settings needed for own bills).
        response = await client.get("/api/v1/config", headers=_auth(landlord_token))
        assert response.status_code == 200

    async def test_get_config_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get("/api/v1/config", headers=_auth(tenant_token))
        assert response.status_code == 403

    async def test_get_config_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/config")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PUT /api/v1/config  (Admin only)
# ---------------------------------------------------------------------------

class TestUpdateConfig:
    async def test_update_config_basic_fields(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.put(
            "/api/v1/config",
            headers=_auth(admin_token),
            json={
                "website_name": "Quan Ly Nha Tro",
                "contact_phone": "0909876543",
                "contact_email": "admin@tro.com",
                "address": "456 Tro St",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True

        # Verify via GET
        get_resp = await client.get("/api/v1/config", headers=_auth(admin_token))
        data = get_resp.json()["data"]
        assert data["website_name"] == "Quan Ly Nha Tro"
        assert data["contact_phone"] == "0909876543"
        assert data["contact_email"] == "admin@tro.com"
        assert data["address"] == "456 Tro St"

    async def test_update_config_pricing(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.put(
            "/api/v1/config",
            headers=_auth(admin_token),
            json={
                "electric_price": 4000,
                "water_price": 20000,
            },
        )
        assert response.status_code == 200

        get_resp = await client.get("/api/v1/config", headers=_auth(admin_token))
        data = get_resp.json()["data"]
        assert data["electric_price"] == 4000
        assert data["water_price"] == 20000

    async def test_update_config_bank_fields(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.put(
            "/api/v1/config",
            headers=_auth(admin_token),
            json={
                "bank_short_code": "VCB",
                "bank_account_number": "1234567890",
                "bank_account_name": "NGUYEN VAN A",
            },
        )
        assert response.status_code == 200

        get_resp = await client.get("/api/v1/config", headers=_auth(admin_token))
        data = get_resp.json()["data"]
        assert data["bank_short_code"] == "VCB"
        assert data["bank_account_number"] == "1234567890"
        assert data["bank_account_name"] == "NGUYEN VAN A"

    async def test_update_config_all_fields(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.put(
            "/api/v1/config",
            headers=_auth(admin_token),
            json={
                "website_name": "Full Config",
                "logo_url": "https://example.com/logo.png",
                "contact_phone": "0900000000",
                "contact_email": "full@test.com",
                "address": "Full Address",
                "payment_api_key": "pk_test_123",
                "payment_secret_key": "sk_test_456",
                "payment_return_url": "https://example.com/return",
                "momo_partner_code": "MOMO123",
                "bank_short_code": "TCB",
                "bank_account_number": "9876543210",
                "bank_account_name": "TRAN VAN B",
                "sepay_webhook_token": "sepay_token_abc",
                "electric_price": 3500,
                "water_price": 15000,
            },
        )
        assert response.status_code == 200

        get_resp = await client.get("/api/v1/config", headers=_auth(admin_token))
        data = get_resp.json()["data"]
        assert data["website_name"] == "Full Config"
        assert data["logo_url"] == "https://example.com/logo.png"
        assert data["contact_phone"] == "0900000000"
        assert data["contact_email"] == "full@test.com"
        assert data["address"] == "Full Address"
        assert data["payment_api_key"] == "pk_test_123"
        # Secret fields are masked in GET response
        assert data["payment_secret_key"] == "***"
        assert data["payment_return_url"] == "https://example.com/return"
        assert data["momo_partner_code"] == "MOMO123"
        assert data["bank_short_code"] == "TCB"
        assert data["bank_account_number"] == "9876543210"
        assert data["bank_account_name"] == "TRAN VAN B"
        assert data["sepay_webhook_token"] == "***"
        assert data["electric_price"] == 3500
        assert data["water_price"] == 15000

    async def test_update_config_partial_update(
        self, client: AsyncClient, admin_token: str
    ):
        """First set some fields, then update only one — others should persist."""
        await client.put(
            "/api/v1/config",
            headers=_auth(admin_token),
            json={
                "website_name": "First Pass",
                "electric_price": 3000,
            },
        )

        # Second update — only change electric_price
        await client.put(
            "/api/v1/config",
            headers=_auth(admin_token),
            json={"electric_price": 5000},
        )

        get_resp = await client.get("/api/v1/config", headers=_auth(admin_token))
        data = get_resp.json()["data"]
        assert data["electric_price"] == 5000
        # website_name from first update should still be there
        assert data["website_name"] == "First Pass"

    async def test_update_config_landlord_allowed(
        self, client: AsyncClient, landlord_token: str
    ):
        # Landlord can update non-meter-mode config (e.g. bank, prices).
        response = await client.put(
            "/api/v1/config",
            headers=_auth(landlord_token),
            json={"website_name": "Landlord set"},
        )
        assert response.status_code == 200

    async def test_update_config_meter_mode_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str
    ):
        # meter_mode change is admin-only.
        response = await client.put(
            "/api/v1/config",
            headers=_auth(landlord_token),
            json={"meter_mode": "IOT"},
        )
        assert response.status_code == 403

    async def test_update_config_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.put(
            "/api/v1/config",
            headers=_auth(tenant_token),
            json={"website_name": "Nope"},
        )
        assert response.status_code == 403

    async def test_update_config_unauthenticated(self, client: AsyncClient):
        response = await client.put(
            "/api/v1/config",
            json={"website_name": "Nope"},
        )
        assert response.status_code == 401
