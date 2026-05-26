"""
Integration tests for /api/v1/customers/* endpoints.

Access rules:
- GET, POST, PUT:  Admin (0) or Landlord (1)
- DELETE:          Admin (0) only
- Tenant (2) is forbidden from all endpoints.
"""

import pytest
from datetime import date
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import Account
from app.models.bill import Bill
from app.models.contract import Contract
from app.models.customer import Customer
from app.models.room import Room


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _create_customer_via_api(
    client: AsyncClient, token: str, **overrides
) -> dict:
    """Create a customer through the API and return the full response data."""
    payload = {
        "full_name": overrides.get("full_name", "Test Customer"),
        "phone": overrides.get("phone", "0901111222"),
        "email": overrides.get("email", "customer@example.com"),
        "cccd": overrides.get("cccd"),
        "date_of_birth": overrides.get("date_of_birth"),
        "gender": overrides.get("gender"),
        "place_of_origin": overrides.get("place_of_origin"),
        "permanent_address": overrides.get("permanent_address", "123 Test St"),
    }
    resp = await client.post("/api/v1/customers", headers=_auth(token), json=payload)
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


# ---------------------------------------------------------------------------
# POST /api/v1/customers  (Admin + Landlord)
# ---------------------------------------------------------------------------

class TestCreateCustomer:
    async def test_create_customer_landlord_success(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.post(
            "/api/v1/customers",
            headers=_auth(landlord_token),
            json={
                "full_name": "Nguyen Van A",
                "phone": "0901234567",
                "email": "a@test.com",
                "cccd": "012345678901",
                "date_of_birth": "01/02/2000",
                "gender": "Nam",
                "place_of_origin": "Da Nang",
                "permanent_address": "123 Main St",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        data = body["data"]
        # Response should contain customer, account, and possibly contract
        assert "customer" in data
        assert data["customer"]["full_name"] == "Nguyen Van A"
        assert data["customer"]["phone"] == "0901234567"
        assert data["customer"]["date_of_birth"] == "01/02/2000"
        assert data["customer"]["gender"] == "Nam"
        assert data["customer"]["place_of_origin"] == "Da Nang"
        assert data["customer"]["permanent_address"] == "123 Main St"
        assert "account" in data
        assert data["account"]["username"] == "0901234567"
        assert data["account"]["generated_password"] == "0901234567"

    async def test_create_customer_admin_success(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.post(
            "/api/v1/customers",
            headers=_auth(admin_token),
            json={
                "full_name": "Admin Created Customer",
                "phone": "0909876543",
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["customer"]["full_name"] == "Admin Created Customer"

    async def test_create_customer_minimal_fields(
        self, client: AsyncClient, landlord_token: str
    ):
        """Phone is required because tenant credentials default to phone/phone."""
        response = await client.post(
            "/api/v1/customers",
            headers=_auth(landlord_token),
            json={"full_name": "Minimal Customer", "phone": "0903333222"},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["customer"]["full_name"] == "Minimal Customer"

    async def test_create_customer_no_identifier_fails(
        self, client: AsyncClient, landlord_token: str
    ):
        """Creating without phone should fail."""
        response = await client.post(
            "/api/v1/customers",
            headers=_auth(landlord_token),
            json={"full_name": "No Identifier"},
        )
        assert response.status_code == 400

    async def test_create_customer_without_phone_fails_even_with_email_or_cccd(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.post(
            "/api/v1/customers",
            headers=_auth(landlord_token),
            json={
                "full_name": "Email Only",
                "email": "email@test.com",
                "cccd": "123456789012",
            },
        )
        assert response.status_code == 400

    async def test_create_customer_uses_phone_for_default_credentials_and_forces_password_change(
        self, client: AsyncClient, landlord_token: str, db: AsyncSession
    ):
        response = await client.post(
            "/api/v1/customers",
            headers=_auth(landlord_token),
            json={
                "full_name": "Default Credentials",
                "phone": "0908888999",
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["account"]["username"] == "0908888999"
        assert data["account"]["generated_password"] == "0908888999"

        account = (
            await db.execute(
                select(Account).where(Account.username == "0908888999")
            )
        ).scalar_one()
        assert account.phone == "0908888999"
        assert account.must_change_password == 1

    async def test_create_customer_duplicate_phone_fails(
        self, client: AsyncClient, landlord_token: str
    ):
        first = await client.post(
            "/api/v1/customers",
            headers=_auth(landlord_token),
            json={
                "full_name": "First Tenant",
                "phone": "0907777000",
            },
        )
        assert first.status_code == 200

        second = await client.post(
            "/api/v1/customers",
            headers=_auth(landlord_token),
            json={
                "full_name": "Second Tenant",
                "phone": "0907777000",
            },
        )
        assert second.status_code == 400

    async def test_create_customer_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.post(
            "/api/v1/customers",
            headers=_auth(tenant_token),
            json={"full_name": "Forbidden"},
        )
        assert response.status_code == 403

    async def test_create_customer_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/customers",
            json={"full_name": "No Auth"},
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/customers  (Admin + Landlord)
# ---------------------------------------------------------------------------

class TestListCustomers:
    async def test_list_customers_landlord(
        self, client: AsyncClient, landlord_token: str
    ):
        await _create_customer_via_api(client, landlord_token, full_name="Cust1", phone="0900000001")
        await _create_customer_via_api(client, landlord_token, full_name="Cust2", phone="0900000002")

        response = await client.get("/api/v1/customers", headers=_auth(landlord_token))
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert len(body["data"]) >= 2

    async def test_list_customers_pagination(
        self, client: AsyncClient, landlord_token: str
    ):
        for i in range(5):
            await _create_customer_via_api(
                client, landlord_token,
                full_name=f"PageCust{i}",
                phone=f"090100000{i}",
            )

        response = await client.get(
            "/api/v1/customers?page=1&page_size=2", headers=_auth(landlord_token)
        )
        body = response.json()
        assert len(body["data"]) == 2
        assert body["pagination"]["total_items"] >= 5
        assert body["pagination"]["page"] == 1

    async def test_list_customers_search(
        self, client: AsyncClient, landlord_token: str
    ):
        await _create_customer_via_api(
            client, landlord_token,
            full_name="UniqueCustomerName",
            phone="0908888777",
        )

        response = await client.get(
            "/api/v1/customers?search=UniqueCustomerName",
            headers=_auth(landlord_token),
        )
        body = response.json()
        assert body["success"] is True
        assert any(c["full_name"] == "UniqueCustomerName" for c in body["data"])

    async def test_list_customers_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get("/api/v1/customers", headers=_auth(tenant_token))
        assert response.status_code == 403

    async def test_list_customers_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/customers")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/customers/{customer_id}  (Admin + Landlord)
# ---------------------------------------------------------------------------

class TestGetCustomer:
    async def test_get_customer_success(
        self, client: AsyncClient, landlord_token: str
    ):
        data = await _create_customer_via_api(
            client, landlord_token, full_name="GetMeCustomer", phone="0907777666"
        )
        customer_id = data["customer"]["customer_id"]

        response = await client.get(
            f"/api/v1/customers/{customer_id}", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        result = response.json()["data"]
        assert result["full_name"] == "GetMeCustomer"
        assert result["customer_id"] == customer_id

    async def test_get_customer_not_found(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/customers/99999", headers=_auth(landlord_token)
        )
        assert response.status_code == 404

    async def test_get_customer_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get(
            "/api/v1/customers/1", headers=_auth(tenant_token)
        )
        assert response.status_code == 403

    async def test_get_customer_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/customers/1")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PUT /api/v1/customers/{customer_id}  (Admin + Landlord)
# ---------------------------------------------------------------------------

class TestUpdateCustomer:
    async def test_update_customer_name(
        self, client: AsyncClient, landlord_token: str
    ):
        data = await _create_customer_via_api(
            client, landlord_token, full_name="OldName", phone="0906666555"
        )
        customer_id = data["customer"]["customer_id"]

        response = await client.put(
            f"/api/v1/customers/{customer_id}",
            headers=_auth(landlord_token),
            json={"full_name": "NewName"},
        )
        assert response.status_code == 200
        result = response.json()["data"]
        assert result["full_name"] == "NewName"

    async def test_update_customer_multiple_fields(
        self, client: AsyncClient, landlord_token: str
    ):
        data = await _create_customer_via_api(
            client, landlord_token, full_name="MultiUpdate", phone="0905555444"
        )
        customer_id = data["customer"]["customer_id"]

        response = await client.put(
            f"/api/v1/customers/{customer_id}",
            headers=_auth(landlord_token),
            json={
                "full_name": "Updated Multi",
                "phone": "0909999888",
                "email": "updated@test.com",
                "date_of_birth": "10/10/2001",
                "gender": "Nu",
                "place_of_origin": "Can Tho",
                "permanent_address": "456 Updated St",
            },
        )
        assert response.status_code == 200
        result = response.json()["data"]
        assert result["full_name"] == "Updated Multi"
        assert result["phone"] == "0909999888"
        assert result["email"] == "updated@test.com"
        assert result["date_of_birth"] == "10/10/2001"
        assert result["gender"] == "Nu"
        assert result["place_of_origin"] == "Can Tho"
        assert result["permanent_address"] == "456 Updated St"

    async def test_update_customer_not_found(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.put(
            "/api/v1/customers/99999",
            headers=_auth(landlord_token),
            json={"full_name": "Ghost"},
        )
        assert response.status_code == 404

    async def test_update_customer_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.put(
            "/api/v1/customers/1",
            headers=_auth(tenant_token),
            json={"full_name": "Nope"},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# DELETE /api/v1/customers/{customer_id}  (Admin only)
# ---------------------------------------------------------------------------

class TestDeleteCustomer:
    async def test_delete_customer_admin_success(
        self, client: AsyncClient, admin_token: str
    ):
        data = await _create_customer_via_api(
            client, admin_token, full_name="DeleteMe", phone="0904444333"
        )
        customer_id = data["customer"]["customer_id"]

        response = await client.delete(
            f"/api/v1/customers/{customer_id}", headers=_auth(admin_token)
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

        # Verify it's gone
        get_resp = await client.get(
            f"/api/v1/customers/{customer_id}", headers=_auth(admin_token)
        )
        assert get_resp.status_code == 404

    async def test_delete_customer_not_found(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.delete(
            "/api/v1/customers/99999", headers=_auth(admin_token)
        )
        assert response.status_code == 404

    async def test_delete_customer_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.delete(
            "/api/v1/customers/1", headers=_auth(landlord_token)
        )
        assert response.status_code == 403

    async def test_delete_customer_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.delete(
            "/api/v1/customers/1", headers=_auth(tenant_token)
        )
        assert response.status_code == 403


class TestCustomerBillsTenantAccess:
    async def test_tenant_can_get_own_bills(
        self,
        client: AsyncClient,
        db: AsyncSession,
        tenant_user: Account,
        tenant_token: str,
    ):
        customer = Customer(full_name="Tenant Owner", account_id=tenant_user.account_id, phone="0901111000")
        db.add(customer)
        await db.flush()

        room = Room(room_number="TEN-01", price=2_000_000, status=1)
        db.add(room)
        await db.flush()

        contract = Contract(
            customer_id=customer.customer_id,
            room_id=room.room_id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            deposit=500_000,
            status=2,
        )
        db.add(contract)
        await db.flush()

        bill = Bill(
            contract_id=contract.contract_id,
            month=3,
            year=2026,
            total_amount=2_500_000,
            paid=0,
        )
        db.add(bill)
        await db.flush()

        response = await client.get(
            f"/api/v1/customers/{customer.customer_id}/bills",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 200
        assert len(response.json()["data"]) == 1

    async def test_tenant_cannot_get_other_customer_bills(
        self,
        client: AsyncClient,
        db: AsyncSession,
        tenant_user: Account,
        tenant_token: str,
    ):
        own_customer = Customer(full_name="Tenant Owner", account_id=tenant_user.account_id, phone="0901111001")
        other_customer = Customer(full_name="Other Tenant", phone="0902222000")
        db.add(own_customer)
        db.add(other_customer)
        await db.flush()

        room = Room(room_number="TEN-02", price=2_000_000, status=1)
        db.add(room)
        await db.flush()

        contract = Contract(
            customer_id=other_customer.customer_id,
            room_id=room.room_id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            deposit=500_000,
            status=2,
        )
        db.add(contract)
        await db.flush()

        bill = Bill(
            contract_id=contract.contract_id,
            month=3,
            year=2026,
            total_amount=2_500_000,
            paid=0,
        )
        db.add(bill)
        await db.flush()

        response = await client.get(
            f"/api/v1/customers/{other_customer.customer_id}/bills",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 403
