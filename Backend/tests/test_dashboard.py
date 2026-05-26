"""
Integration tests for /api/v1/dashboard/* endpoints (admin + landlord only).
"""

import pytest
import pytest_asyncio
from datetime import date
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account, Customer, Room, Contract, Bill, SoDienNuoc


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def dashboard_data(db: AsyncSession, landlord_user: Account):
    """Seed rooms, contracts, and bills for dashboard queries."""
    # Rooms
    room1 = Room(room_number="D01", price=3_000_000, status=1)  # Rented
    room2 = Room(room_number="D02", price=2_500_000, status=0)  # Empty
    room3 = Room(room_number="D03", price=2_000_000, status=2)  # Maintenance
    db.add_all([room1, room2, room3])
    await db.flush()

    # Customer (needs an account for foreign key)
    customer = Customer(
        full_name="Dashboard Tenant",
        phone="0900000001",
    )
    db.add(customer)
    await db.flush()

    # Active contract
    contract = Contract(
        customer_id=customer.customer_id,
        room_id=room1.room_id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        deposit=3_000_000,
        status=2,
    )
    db.add(contract)
    await db.flush()

    # Bills
    bill_paid = Bill(
        contract_id=contract.contract_id,
        month=1, year=2026,
        total_amount=3_500_000,
        paid=1,
    )
    bill_unpaid = Bill(
        contract_id=contract.contract_id,
        month=2, year=2026,
        total_amount=4_000_000,
        paid=0,
    )
    db.add_all([bill_paid, bill_unpaid])
    await db.flush()

    # Utility readings
    util1 = SoDienNuoc(
        room_id=room1.room_id,
        month=1, year=2026,
        electric_start=0, electric_end=100,
        water_start=0, water_end=10,
    )
    util2 = SoDienNuoc(
        room_id=room1.room_id,
        month=2, year=2026,
        electric_start=100, electric_end=250,
        water_start=10, water_end=22,
    )
    db.add_all([util1, util2])
    await db.flush()

    return {
        "rooms": [room1, room2, room3],
        "customer": customer,
        "contract": contract,
        "bills": [bill_paid, bill_unpaid],
    }


# ---------------------------------------------------------------------------
# GET /api/v1/dashboard/summary
# ---------------------------------------------------------------------------

class TestDashboardSummary:
    async def test_summary_landlord(
        self, client: AsyncClient, landlord_token: str, dashboard_data: dict,
    ):
        resp = await client.get("/api/v1/dashboard/summary", headers=_auth(landlord_token))
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        data = body["data"]
        # Should contain summary fields
        assert data is not None

    async def test_summary_admin(
        self, client: AsyncClient, admin_token: str, dashboard_data: dict,
    ):
        resp = await client.get("/api/v1/dashboard/summary", headers=_auth(admin_token))
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    async def test_summary_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get("/api/v1/dashboard/summary", headers=_auth(tenant_token))
        assert resp.status_code == 403

    async def test_summary_unauthenticated(self, client: AsyncClient):
        resp = await client.get("/api/v1/dashboard/summary")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/dashboard/revenue?year=2026
# ---------------------------------------------------------------------------

class TestDashboardRevenue:
    async def test_revenue_landlord(
        self, client: AsyncClient, landlord_token: str, dashboard_data: dict,
    ):
        resp = await client.get(
            "/api/v1/dashboard/revenue?year=2026", headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        data = body["data"]
        assert isinstance(data, list)

    async def test_revenue_admin(
        self, client: AsyncClient, admin_token: str, dashboard_data: dict,
    ):
        resp = await client.get(
            "/api/v1/dashboard/revenue?year=2026", headers=_auth(admin_token),
        )
        assert resp.status_code == 200

    async def test_revenue_with_quarter(
        self, client: AsyncClient, landlord_token: str, dashboard_data: dict,
    ):
        resp = await client.get(
            "/api/v1/dashboard/revenue?year=2026&quarter=1",
            headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    async def test_revenue_missing_year(
        self, client: AsyncClient, landlord_token: str,
    ):
        """year is required (Query(...))."""
        resp = await client.get(
            "/api/v1/dashboard/revenue", headers=_auth(landlord_token),
        )
        assert resp.status_code == 422

    async def test_revenue_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get(
            "/api/v1/dashboard/revenue?year=2026", headers=_auth(tenant_token),
        )
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/dashboard/room-status
# ---------------------------------------------------------------------------

class TestDashboardRoomStatus:
    async def test_room_status_landlord(
        self, client: AsyncClient, landlord_token: str, dashboard_data: dict,
    ):
        resp = await client.get(
            "/api/v1/dashboard/room-status", headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        data = body["data"]
        assert data is not None

    async def test_room_status_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get(
            "/api/v1/dashboard/room-status", headers=_auth(tenant_token),
        )
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/dashboard/utility-chart?year=2026
# ---------------------------------------------------------------------------

class TestDashboardUtilityChart:
    async def test_utility_chart_landlord(
        self, client: AsyncClient, landlord_token: str, dashboard_data: dict,
    ):
        resp = await client.get(
            "/api/v1/dashboard/utility-chart?year=2026",
            headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        data = body["data"]
        assert isinstance(data, list)

    async def test_utility_chart_missing_year(
        self, client: AsyncClient, landlord_token: str,
    ):
        resp = await client.get(
            "/api/v1/dashboard/utility-chart", headers=_auth(landlord_token),
        )
        assert resp.status_code == 422

    async def test_utility_chart_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get(
            "/api/v1/dashboard/utility-chart?year=2026", headers=_auth(tenant_token),
        )
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/dashboard/unpaid-summary
# ---------------------------------------------------------------------------

class TestDashboardUnpaidSummary:
    async def test_unpaid_summary_landlord(
        self, client: AsyncClient, landlord_token: str, dashboard_data: dict,
    ):
        resp = await client.get(
            "/api/v1/dashboard/unpaid-summary", headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True

    async def test_unpaid_summary_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get(
            "/api/v1/dashboard/unpaid-summary", headers=_auth(tenant_token),
        )
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/dashboard/summary — empty database
# ---------------------------------------------------------------------------

class TestDashboardEmpty:
    async def test_summary_empty_db(
        self, client: AsyncClient, landlord_token: str,
    ):
        """Dashboard summary should work even with no data."""
        resp = await client.get("/api/v1/dashboard/summary", headers=_auth(landlord_token))
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    async def test_revenue_empty_db(
        self, client: AsyncClient, landlord_token: str,
    ):
        resp = await client.get(
            "/api/v1/dashboard/revenue?year=2026", headers=_auth(landlord_token),
        )
        assert resp.status_code == 200

    async def test_room_status_empty_db(
        self, client: AsyncClient, landlord_token: str,
    ):
        resp = await client.get(
            "/api/v1/dashboard/room-status", headers=_auth(landlord_token),
        )
        assert resp.status_code == 200
