"""
Integration tests for /api/v1/services/* endpoints.

Access rules:
- GET (list/get):     any authenticated user (get_current_user)
- POST, PUT:          Admin (0) or Landlord (1)
- DELETE:             Admin (0) only
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.service import Service


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _create_service_via_api(client: AsyncClient, token: str, **overrides) -> dict:
    """Create a service through the API and return the response data."""
    payload = {
        "service_name": overrides.get("service_name", "Internet"),
        "unit_price": overrides.get("unit_price", 100_000),
        "unit": overrides.get("unit", "thang"),
        "description": overrides.get("description", "Monthly internet"),
    }
    resp = await client.post("/api/v1/services", headers=_auth(token), json=payload)
    assert resp.status_code == 200
    return resp.json()["data"]


# ---------------------------------------------------------------------------
# POST /api/v1/services  (Admin + Landlord)
# ---------------------------------------------------------------------------

class TestCreateService:
    async def test_create_service_landlord(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.post(
            "/api/v1/services",
            headers=_auth(landlord_token),
            json={
                "service_name": "Electricity",
                "unit_price": 3500,
                "unit": "kWh",
                "description": "Electricity per kWh",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        data = body["data"]
        assert data["service_name"] == "Electricity"
        assert data["unit_price"] == 3500
        assert data["unit"] == "kWh"
        assert data["description"] == "Electricity per kWh"
        assert "service_id" in data

    async def test_create_service_admin(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.post(
            "/api/v1/services",
            headers=_auth(admin_token),
            json={
                "service_name": "Water",
                "unit_price": 15000,
                "unit": "m3",
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["service_name"] == "Water"

    async def test_create_service_minimal(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.post(
            "/api/v1/services",
            headers=_auth(landlord_token),
            json={
                "service_name": "Parking",
                "unit_price": 50_000,
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["service_name"] == "Parking"
        assert data["unit"] is None

    async def test_create_service_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.post(
            "/api/v1/services",
            headers=_auth(tenant_token),
            json={"service_name": "X", "unit_price": 1},
        )
        assert response.status_code == 403

    async def test_create_service_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/services",
            json={"service_name": "X", "unit_price": 1},
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/services  (any authenticated user)
# ---------------------------------------------------------------------------

class TestListServices:
    async def test_list_services_landlord(
        self, client: AsyncClient, landlord_token: str
    ):
        await _create_service_via_api(client, landlord_token, service_name="Svc1")
        await _create_service_via_api(client, landlord_token, service_name="Svc2")

        response = await client.get("/api/v1/services", headers=_auth(landlord_token))
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert len(body["data"]) >= 2

    async def test_list_services_admin(
        self, client: AsyncClient, admin_token: str
    ):
        await _create_service_via_api(client, admin_token, service_name="AdminSvc")

        response = await client.get("/api/v1/services", headers=_auth(admin_token))
        assert response.status_code == 200
        assert len(response.json()["data"]) >= 1

    async def test_list_services_tenant_can_access(
        self, client: AsyncClient, landlord_token: str, tenant_token: str
    ):
        """Tenant can list services (get_current_user, not role-restricted)."""
        await _create_service_via_api(client, landlord_token, service_name="TenantVisible")

        response = await client.get("/api/v1/services", headers=_auth(tenant_token))
        assert response.status_code == 200

    async def test_list_services_search(
        self, client: AsyncClient, landlord_token: str
    ):
        await _create_service_via_api(client, landlord_token, service_name="UniqueSearchable")
        await _create_service_via_api(client, landlord_token, service_name="OtherService")

        response = await client.get(
            "/api/v1/services?search=UniqueSearchable", headers=_auth(landlord_token)
        )
        body = response.json()
        assert body["success"] is True
        assert any(s["service_name"] == "UniqueSearchable" for s in body["data"])

    async def test_list_services_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/services")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/services/{service_id}
# ---------------------------------------------------------------------------

class TestGetService:
    async def test_get_service_success(
        self, client: AsyncClient, landlord_token: str
    ):
        svc = await _create_service_via_api(client, landlord_token, service_name="GetMe")

        response = await client.get(
            f"/api/v1/services/{svc['service_id']}", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["service_name"] == "GetMe"

    async def test_get_service_not_found(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/services/99999", headers=_auth(landlord_token)
        )
        assert response.status_code == 404

    async def test_get_service_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/services/1")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PUT /api/v1/services/{service_id}  (Admin + Landlord)
# ---------------------------------------------------------------------------

class TestUpdateService:
    async def test_update_service_name(
        self, client: AsyncClient, landlord_token: str
    ):
        svc = await _create_service_via_api(client, landlord_token, service_name="OldName")

        response = await client.put(
            f"/api/v1/services/{svc['service_id']}",
            headers=_auth(landlord_token),
            json={"service_name": "NewName"},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["service_name"] == "NewName"

    async def test_update_service_price(
        self, client: AsyncClient, landlord_token: str
    ):
        svc = await _create_service_via_api(client, landlord_token, unit_price=1000)

        response = await client.put(
            f"/api/v1/services/{svc['service_id']}",
            headers=_auth(landlord_token),
            json={"unit_price": 2000},
        )
        assert response.status_code == 200
        assert response.json()["data"]["unit_price"] == 2000

    async def test_update_service_all_fields(
        self, client: AsyncClient, admin_token: str
    ):
        svc = await _create_service_via_api(client, admin_token, service_name="AllFieldsSvc")

        response = await client.put(
            f"/api/v1/services/{svc['service_id']}",
            headers=_auth(admin_token),
            json={
                "service_name": "Updated All",
                "unit_price": 5000,
                "unit": "m3",
                "description": "Updated description",
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["service_name"] == "Updated All"
        assert data["unit_price"] == 5000
        assert data["unit"] == "m3"
        assert data["description"] == "Updated description"

    async def test_update_service_not_found(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.put(
            "/api/v1/services/99999",
            headers=_auth(landlord_token),
            json={"service_name": "Ghost"},
        )
        assert response.status_code == 404

    async def test_update_service_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.put(
            "/api/v1/services/1",
            headers=_auth(tenant_token),
            json={"service_name": "Nope"},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# DELETE /api/v1/services/{service_id}  (Admin only)
# ---------------------------------------------------------------------------

class TestDeleteService:
    async def test_delete_service_admin_success(
        self, client: AsyncClient, admin_token: str
    ):
        svc = await _create_service_via_api(client, admin_token, service_name="DeleteMe")

        response = await client.delete(
            f"/api/v1/services/{svc['service_id']}", headers=_auth(admin_token)
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

        # Verify it's gone
        get_resp = await client.get(
            f"/api/v1/services/{svc['service_id']}", headers=_auth(admin_token)
        )
        assert get_resp.status_code == 404

    async def test_delete_service_not_found(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.delete(
            "/api/v1/services/99999", headers=_auth(admin_token)
        )
        assert response.status_code == 404

    async def test_delete_service_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.delete(
            "/api/v1/services/1", headers=_auth(landlord_token)
        )
        assert response.status_code == 403

    async def test_delete_service_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.delete(
            "/api/v1/services/1", headers=_auth(tenant_token)
        )
        assert response.status_code == 403
