"""
Integration tests for /api/v1/contracts/* endpoints.
"""

import pytest
from datetime import date
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account, Customer, Room, Contract


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _setup_room(db: AsyncSession, room_number: str = "101", price: float = 2_000_000) -> Room:
    room = Room(room_number=room_number, price=price, status=0)
    db.add(room)
    await db.flush()
    return room


async def _setup_customer(db: AsyncSession, full_name: str = "Nguyen Van A", account_id: int | None = None) -> Customer:
    customer = Customer(full_name=full_name, phone="0901234567", account_id=account_id)
    db.add(customer)
    await db.flush()
    return customer


async def _setup_contract(
    db: AsyncSession,
    customer_id: int,
    room_id: int,
    status: int = 0,
    deposit: float = 1_000_000,
) -> Contract:
    contract = Contract(
        customer_id=customer_id,
        room_id=room_id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        deposit=deposit,
        status=status,
    )
    db.add(contract)
    await db.flush()
    return contract


# ---------------------------------------------------------------------------
# POST /api/v1/contracts  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestCreateContract:
    async def test_create_contract_landlord_success(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        customer = await _setup_customer(db)

        response = await client.post(
            "/api/v1/contracts",
            headers=_auth(landlord_token),
            json={
                "customer_id": customer.customer_id,
                "room_id": room.room_id,
                "start_date": "2026-04-01",
                "end_date": "2027-03-31",
                "deposit": 2_000_000,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        data = body["data"]
        assert data["customer_id"] == customer.customer_id
        assert data["room_id"] == room.room_id
        assert data["deposit"] == 2_000_000
        assert data["status"] == 0  # Draft

    async def test_create_contract_admin_success(
        self, client: AsyncClient, db: AsyncSession, admin_token: str
    ):
        room = await _setup_room(db, "A01")
        customer = await _setup_customer(db, "Tran B")

        response = await client.post(
            "/api/v1/contracts",
            headers=_auth(admin_token),
            json={
                "customer_id": customer.customer_id,
                "room_id": room.room_id,
                "start_date": "2026-04-01",
                "end_date": "2027-03-31",
                "deposit": 500_000,
            },
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_create_contract_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)
        customer = await _setup_customer(db)

        response = await client.post(
            "/api/v1/contracts",
            headers=_auth(tenant_token),
            json={
                "customer_id": customer.customer_id,
                "room_id": room.room_id,
                "start_date": "2026-04-01",
                "end_date": "2027-03-31",
                "deposit": 1_000_000,
            },
        )
        assert response.status_code == 403

    async def test_create_contract_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/contracts",
            json={
                "customer_id": 1,
                "room_id": 1,
                "start_date": "2026-04-01",
                "end_date": "2027-03-31",
                "deposit": 0,
            },
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/contracts  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestListContracts:
    async def test_list_contracts_landlord(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db, "A101")
        customer = await _setup_customer(db, "Nguyen Van A")
        await _setup_contract(db, customer.customer_id, room.room_id)

        response = await client.get("/api/v1/contracts", headers=_auth(landlord_token))
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert len(body["data"]) >= 1
        assert body["data"][0]["customer_name"] == "Nguyen Van A"
        assert body["data"][0]["room_number"] == "A101"

    async def test_list_contracts_with_pagination(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room1 = await _setup_room(db, "R01")
        room2 = await _setup_room(db, "R02")
        room3 = await _setup_room(db, "R03")
        cust = await _setup_customer(db)
        await _setup_contract(db, cust.customer_id, room1.room_id)
        await _setup_contract(db, cust.customer_id, room2.room_id)
        await _setup_contract(db, cust.customer_id, room3.room_id)

        response = await client.get(
            "/api/v1/contracts?page=1&page_size=2", headers=_auth(landlord_token)
        )
        body = response.json()
        assert len(body["data"]) == 2
        assert body["pagination"]["total_items"] == 3

    async def test_list_contracts_filter_by_status(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room1 = await _setup_room(db, "S01")
        room2 = await _setup_room(db, "S02")
        cust = await _setup_customer(db)
        await _setup_contract(db, cust.customer_id, room1.room_id, status=0)
        await _setup_contract(db, cust.customer_id, room2.room_id, status=2)

        response = await client.get(
            "/api/v1/contracts?status=2", headers=_auth(landlord_token)
        )
        body = response.json()
        assert all(c["status"] == 2 for c in body["data"])

    async def test_list_contracts_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get("/api/v1/contracts", headers=_auth(tenant_token))
        assert response.status_code == 403

    async def test_list_contracts_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/contracts")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/contracts/{id}  (any authenticated user)
# ---------------------------------------------------------------------------

class TestGetContract:
    async def test_get_contract_by_id(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db, "B202")
        cust = await _setup_customer(db, "Tran Thi B")
        contract = await _setup_contract(db, cust.customer_id, room.room_id)

        response = await client.get(
            f"/api/v1/contracts/{contract.contract_id}",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["contract_id"] == contract.contract_id
        assert data["room_id"] == room.room_id
        assert data["customer_name"] == "Tran Thi B"
        assert data["room_number"] == "B202"

    async def test_get_contract_tenant_can_access_own_contract(
        self,
        client: AsyncClient,
        db: AsyncSession,
        tenant_user: Account,
        tenant_token: str,
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db, account_id=tenant_user.account_id)
        contract = await _setup_contract(db, cust.customer_id, room.room_id)

        response = await client.get(
            f"/api/v1/contracts/{contract.contract_id}",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 200

    async def test_get_contract_tenant_forbidden_other_contract(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id)

        response = await client.get(
            f"/api/v1/contracts/{contract.contract_id}",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 403

    async def test_get_nonexistent_contract(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/contracts/99999", headers=_auth(landlord_token)
        )
        assert response.status_code == 404

    async def test_get_contract_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/contracts/1")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PUT /api/v1/contracts/{id}  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestUpdateContract:
    async def test_update_contract_deposit(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id)

        response = await client.put(
            f"/api/v1/contracts/{contract.contract_id}",
            headers=_auth(landlord_token),
            json={"deposit": 3_000_000},
        )
        assert response.status_code == 200
        assert response.json()["data"]["deposit"] == 3_000_000

    async def test_update_contract_note(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id)

        response = await client.put(
            f"/api/v1/contracts/{contract.contract_id}",
            headers=_auth(landlord_token),
            json={"note": "Updated note"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["note"] == "Updated note"

    async def test_update_contract_dates(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id)

        response = await client.put(
            f"/api/v1/contracts/{contract.contract_id}",
            headers=_auth(landlord_token),
            json={"end_date": "2027-06-30"},
        )
        assert response.status_code == 200
        assert "2027-06-30" in response.json()["data"]["end_date"]

    async def test_update_contract_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id)

        response = await client.put(
            f"/api/v1/contracts/{contract.contract_id}",
            headers=_auth(tenant_token),
            json={"deposit": 999},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /api/v1/contracts/{id}/terminate  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestTerminateContract:
    async def test_terminate_active_contract(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id, status=2)

        response = await client.patch(
            f"/api/v1/contracts/{contract.contract_id}/terminate",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_terminate_nonexistent_contract(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.patch(
            "/api/v1/contracts/99999/terminate",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 400

    async def test_terminate_contract_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id, status=2)

        response = await client.patch(
            f"/api/v1/contracts/{contract.contract_id}/terminate",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /api/v1/contracts/{id}/cancel  (Admin only)
# ---------------------------------------------------------------------------

class TestCancelContract:
    async def test_cancel_contract_admin(
        self, client: AsyncClient, db: AsyncSession, admin_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id, status=0)

        response = await client.patch(
            f"/api/v1/contracts/{contract.contract_id}/cancel",
            headers=_auth(admin_token),
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_cancel_contract_landlord_forbidden(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id, status=0)

        response = await client.patch(
            f"/api/v1/contracts/{contract.contract_id}/cancel",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 403

    async def test_cancel_contract_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id)

        response = await client.patch(
            f"/api/v1/contracts/{contract.contract_id}/cancel",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 403

    async def test_cancel_nonexistent_contract(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.patch(
            "/api/v1/contracts/99999/cancel",
            headers=_auth(admin_token),
        )
        assert response.status_code == 400


# ---------------------------------------------------------------------------
# PATCH /api/v1/contracts/{id}/renew  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestRenewContract:
    async def test_renew_contract_success(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id, status=2)

        response = await client.patch(
            f"/api/v1/contracts/{contract.contract_id}/renew",
            headers=_auth(landlord_token),
            json={"new_end_date": "2028-12-31"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True

    async def test_renew_contract_with_new_price(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id, status=2)

        response = await client.patch(
            f"/api/v1/contracts/{contract.contract_id}/renew",
            headers=_auth(landlord_token),
            json={"new_end_date": "2028-06-30", "new_price": 3_000_000},
        )
        assert response.status_code == 200

    async def test_renew_contract_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        contract = await _setup_contract(db, cust.customer_id, room.room_id, status=2)

        response = await client.patch(
            f"/api/v1/contracts/{contract.contract_id}/renew",
            headers=_auth(tenant_token),
            json={"new_end_date": "2028-12-31"},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/contracts/expiring  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestExpiringContracts:
    async def test_expiring_contracts(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        cust = await _setup_customer(db)
        # Contract ending soon (within 30 days from 2026-03-17)
        contract = Contract(
            customer_id=cust.customer_id,
            room_id=room.room_id,
            start_date=date(2025, 4, 1),
            end_date=date(2026, 4, 10),
            deposit=1_000_000,
            status=2,
        )
        db.add(contract)
        await db.flush()

        response = await client.get(
            "/api/v1/contracts/expiring", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_expiring_contracts_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get(
            "/api/v1/contracts/expiring", headers=_auth(tenant_token)
        )
        assert response.status_code == 403
