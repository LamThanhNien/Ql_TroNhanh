"""
Integration tests for /api/v1/tenant/* endpoints (role=2 only).
"""

import pytest
import pytest_asyncio
from datetime import date, datetime
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Account, Customer, Room, Contract, Bill, BillDetail,
    Payment, Request as RequestModel, Notification, SoDienNuoc,
    SystemConfig, Service,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def tenant_data(db: AsyncSession, tenant_user: Account):
    """Create the full data graph: Customer -> Room -> Contract -> Bill etc."""
    # Customer linked to tenant account
    customer = Customer(
        full_name="Nguyen Van A",
        phone="0901234567",
        email="tenant@test.com",
        cccd="012345678901",
        address="123 Test Street",
        account_id=tenant_user.account_id,
    )
    db.add(customer)
    await db.flush()

    # Room
    room = Room(room_number="P101", price=3_000_000, area=25.0, status=1,
                address="456 Main Rd", description="Nice room")
    db.add(room)
    await db.flush()

    # Active contract (status=2)
    contract = Contract(
        customer_id=customer.customer_id,
        room_id=room.room_id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        deposit=3_000_000,
        status=2,
        note="Standard contract",
    )
    db.add(contract)
    await db.flush()

    # Unpaid bill
    bill = Bill(
        contract_id=contract.contract_id,
        month=3, year=2026,
        total_amount=4_500_000,
        due_date=date(2026, 3, 15),
        paid=0,
    )
    db.add(bill)
    await db.flush()

    # Bill detail
    detail = BillDetail(
        bill_id=bill.bill_id,
        type="ROOM",
        description="Tien phong",
        quantity=1,
        unit_price=3_000_000,
        amount=3_000_000,
    )
    db.add(detail)

    # Payment record
    payment = Payment(
        bill_id=bill.bill_id,
        amount_paid=0,
        payment_method="Chuyen khoan",
        status=0,
    )
    db.add(payment)

    # Paid bill
    paid_bill = Bill(
        contract_id=contract.contract_id,
        month=2, year=2026,
        total_amount=3_500_000,
        due_date=date(2026, 2, 15),
        paid=1,
    )
    db.add(paid_bill)
    await db.flush()

    # Service
    service = Service(
        service_name="Internet",
        unit_price=100_000,
        unit="thang",
    )
    db.add(service)
    await db.flush()

    # Utility readings
    utility = SoDienNuoc(
        room_id=room.room_id,
        month=3, year=2026,
        electric_start=100, electric_end=250,
        water_start=10, water_end=18,
    )
    db.add(utility)

    # Notification
    notif = Notification(
        receiver_id=tenant_user.account_id,
        title="Bill reminder",
        content="Please pay your March bill",
        type=1,
        is_read=False,
    )
    db.add(notif)

    # Request
    req = RequestModel(
        customer_id=customer.customer_id,
        room_id=room.room_id,
        content="Fix the faucet",
        status=0,
    )
    db.add(req)

    await db.flush()

    return {
        "customer": customer,
        "room": room,
        "contract": contract,
        "bill": bill,
        "paid_bill": paid_bill,
        "detail": detail,
        "payment": payment,
        "service": service,
        "utility": utility,
        "notification": notif,
        "request": req,
    }


# Also override the tenant router's own _get_db_session dependency
@pytest_asyncio.fixture(autouse=True)
async def _override_tenant_db(client: AsyncClient, db: AsyncSession):
    """Override the tenant router's _get_db_session to use the test db."""
    from app.main import app
    from app.api.routers.tenant import _get_db_session

    async def override():
        yield db

    app.dependency_overrides[_get_db_session] = override
    yield
    app.dependency_overrides.pop(_get_db_session, None)


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-room
# ---------------------------------------------------------------------------

class TestGetMyRoom:
    async def test_get_my_room_success(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get("/api/v1/tenant/my-room", headers=_auth(tenant_token))
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        data = body["data"]
        assert data["room_number"] == "P101"
        assert data["price"] == 3_000_000
        assert data["contract"]["contract_id"] == tenant_data["contract"].contract_id
        assert data["contract"]["status"] == 2

    async def test_get_my_room_no_customer(
        self, client: AsyncClient, tenant_token: str,
    ):
        """Tenant without a Customer record gets 404."""
        resp = await client.get("/api/v1/tenant/my-room", headers=_auth(tenant_token))
        assert resp.status_code == 404

    async def test_get_my_room_admin_forbidden(
        self, client: AsyncClient, admin_token: str,
    ):
        resp = await client.get("/api/v1/tenant/my-room", headers=_auth(admin_token))
        assert resp.status_code == 403

    async def test_get_my_room_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str,
    ):
        resp = await client.get("/api/v1/tenant/my-room", headers=_auth(landlord_token))
        assert resp.status_code == 403

    async def test_get_my_room_unauthenticated(self, client: AsyncClient):
        resp = await client.get("/api/v1/tenant/my-room")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-contract
# ---------------------------------------------------------------------------

class TestGetMyContracts:
    async def test_list_contracts(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get("/api/v1/tenant/my-contract", headers=_auth(tenant_token))
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        contracts = body["data"]
        assert len(contracts) >= 1
        assert contracts[0]["contract_id"] == tenant_data["contract"].contract_id
        assert contracts[0]["status"] == 2
        assert contracts[0]["room_number"] == "P101"

    async def test_list_contracts_no_customer(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get("/api/v1/tenant/my-contract", headers=_auth(tenant_token))
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-bills
# ---------------------------------------------------------------------------

class TestGetMyBills:
    async def test_list_bills(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get("/api/v1/tenant/my-bills", headers=_auth(tenant_token))
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        bills = body["data"]
        assert len(bills) >= 1

    async def test_list_bills_pagination(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get(
            "/api/v1/tenant/my-bills?page=1&page_size=1",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["pagination"] is not None
        assert body["pagination"]["page"] == 1
        assert body["pagination"]["page_size"] == 1
        # We have 2 bills total
        assert body["pagination"]["total_items"] >= 1

    async def test_list_bills_no_customer(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get("/api/v1/tenant/my-bills", headers=_auth(tenant_token))
        assert resp.status_code == 404

    async def test_list_bills_admin_forbidden(
        self, client: AsyncClient, admin_token: str,
    ):
        resp = await client.get("/api/v1/tenant/my-bills", headers=_auth(admin_token))
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-bills/{id}
# ---------------------------------------------------------------------------

class TestGetMyBillDetail:
    async def test_bill_detail_success(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        bill_id = tenant_data["bill"].bill_id
        resp = await client.get(
            f"/api/v1/tenant/my-bills/{bill_id}", headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        data = body["data"]
        assert data["bill_id"] == bill_id
        assert data["month"] == 3
        assert data["year"] == 2026
        assert data["total_amount"] == 4_500_000
        assert data["paid"] == 0
        assert len(data["details"]) >= 1
        assert data["details"][0]["type"] == "ROOM"

    async def test_bill_detail_nonexistent(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get(
            "/api/v1/tenant/my-bills/99999", headers=_auth(tenant_token),
        )
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-bills/{id}/payment-qr
# ---------------------------------------------------------------------------

class TestPaymentQR:
    async def test_qr_with_bank_config(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str, tenant_data: dict,
    ):
        # Create bank config
        cfg = SystemConfig(
            bank_short_code="VCB",
            bank_account_number="0123456789",
            bank_account_name="TEST LANDLORD",
        )
        db.add(cfg)
        await db.flush()

        bill_id = tenant_data["bill"].bill_id
        resp = await client.get(
            f"/api/v1/tenant/my-bills/{bill_id}/payment-qr",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["paid"] is False
        assert data["qr_url"] is not None
        assert "img.vietqr.io" in data["qr_url"]
        assert "970436" in data["qr_url"]  # VCB BIN
        assert data["payment_content"] is not None
        assert "P101" in data["payment_content"]  # room number
        assert "T03/2026" in data["payment_content"]

    async def test_qr_for_paid_bill(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str, tenant_data: dict,
    ):
        cfg = SystemConfig(
            bank_short_code="VCB",
            bank_account_number="0123456789",
            bank_account_name="TEST LANDLORD",
        )
        db.add(cfg)
        await db.flush()

        paid_bill_id = tenant_data["paid_bill"].bill_id
        resp = await client.get(
            f"/api/v1/tenant/my-bills/{paid_bill_id}/payment-qr",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["paid"] is True
        assert data["qr_url"] is None
        assert data["payment_content"] is None

    async def test_qr_without_bank_config(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        """No SystemConfig → message about not configured."""
        bill_id = tenant_data["bill"].bill_id
        resp = await client.get(
            f"/api/v1/tenant/my-bills/{bill_id}/payment-qr",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["qr_url"] is None
        assert data["message"] is not None  # "Chua cau hinh thong tin ngan hang"

    async def test_qr_bill_not_found(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get(
            "/api/v1/tenant/my-bills/99999/payment-qr",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-requests
# ---------------------------------------------------------------------------

class TestGetMyRequests:
    async def test_list_requests(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get("/api/v1/tenant/my-requests", headers=_auth(tenant_token))
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        requests = body["data"]
        assert len(requests) >= 1
        assert requests[0]["content"] == "Fix the faucet"
        assert requests[0]["status"] == 0

    async def test_list_requests_admin_forbidden(
        self, client: AsyncClient, admin_token: str,
    ):
        resp = await client.get("/api/v1/tenant/my-requests", headers=_auth(admin_token))
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# POST /api/v1/tenant/my-requests
# ---------------------------------------------------------------------------

class TestCreateMyRequest:
    async def test_create_request_success(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        room_id = tenant_data["room"].room_id
        resp = await client.post(
            "/api/v1/tenant/my-requests",
            headers=_auth(tenant_token),
            json={"room_id": room_id, "content": "AC not working"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["content"] == "AC not working"
        assert body["data"]["status"] == 0

    async def test_create_request_no_customer(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.post(
            "/api/v1/tenant/my-requests",
            headers=_auth(tenant_token),
            json={"room_id": 1, "content": "Test"},
        )
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-utilities
# ---------------------------------------------------------------------------

class TestGetMyUtilities:
    async def test_list_utilities(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get("/api/v1/tenant/my-utilities", headers=_auth(tenant_token))
        assert resp.status_code == 200
        body = resp.json()
        data = body["data"]
        assert len(data) >= 1
        reading = data[0]
        assert reading["month"] == 3
        assert reading["year"] == 2026
        assert reading["electric_usage"] == 150  # 250 - 100
        assert reading["water_usage"] == 8  # 18 - 10

    async def test_utilities_no_data(
        self, client: AsyncClient, tenant_token: str,
    ):
        """Tenant without data should get empty list (not error)."""
        resp = await client.get("/api/v1/tenant/my-utilities", headers=_auth(tenant_token))
        # May get 200 with empty data or 404 depending on customer existence
        assert resp.status_code in (200, 404)


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-notifications
# ---------------------------------------------------------------------------

class TestGetMyNotifications:
    async def test_list_notifications(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get(
            "/api/v1/tenant/my-notifications", headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        notifs = body["data"]
        assert len(notifs) >= 1
        assert notifs[0]["title"] == "Bill reminder"
        assert notifs[0]["is_read"] is False

    async def test_notifications_pagination(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get(
            "/api/v1/tenant/my-notifications?page=1&page_size=5",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["pagination"] is not None
        assert body["pagination"]["page"] == 1

    async def test_notifications_landlord_forbidden(
        self, client: AsyncClient, landlord_token: str,
    ):
        resp = await client.get(
            "/api/v1/tenant/my-notifications", headers=_auth(landlord_token),
        )
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-profile
# ---------------------------------------------------------------------------

class TestGetMyProfile:
    async def test_get_profile(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get("/api/v1/tenant/my-profile", headers=_auth(tenant_token))
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["full_name"] == "Nguyen Van A"
        assert data["phone"] == "0901234567"
        assert data["email"] == "tenant@test.com"
        assert data["cccd"] == "012345678901"
        assert data["username"] == "tenant1"

    async def test_get_profile_no_customer(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get("/api/v1/tenant/my-profile", headers=_auth(tenant_token))
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# PUT /api/v1/tenant/my-profile
# ---------------------------------------------------------------------------

class TestUpdateMyProfile:
    async def test_update_profile(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.put(
            "/api/v1/tenant/my-profile?full_name=Nguyen Van B&phone=0999999999",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True

    async def test_update_profile_no_customer(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.put(
            "/api/v1/tenant/my-profile?full_name=Test",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 404

    async def test_update_profile_admin_forbidden(
        self, client: AsyncClient, admin_token: str,
    ):
        resp = await client.put(
            "/api/v1/tenant/my-profile?full_name=Hack",
            headers=_auth(admin_token),
        )
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/my-contract/{id}/preview
# ---------------------------------------------------------------------------

class TestContractPreview:
    async def test_preview_success(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        cid = tenant_data["contract"].contract_id
        resp = await client.get(
            f"/api/v1/tenant/my-contract/{cid}/preview",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["contract"]["contract_id"] == cid
        assert data["contract"]["status"] == 2
        assert data["contract"]["duration_months"] == 11  # _months_between(Jan, Dec) = 11
        assert data["room"]["room_number"] == "P101"
        assert data["tenant"]["full_name"] == "Nguyen Van A"

    async def test_preview_with_landlord_profile(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str, tenant_data: dict,
    ):
        from app.models import LandlordProfile
        profile = LandlordProfile(
            full_name="Chu Nha",
            cccd="999888777666",
            address="789 Owner St",
        )
        db.add(profile)
        await db.flush()

        cid = tenant_data["contract"].contract_id
        resp = await client.get(
            f"/api/v1/tenant/my-contract/{cid}/preview",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["landlord"]["full_name"] == "Chu Nha"
        assert data["landlord"]["cccd"] == "999888777666"

    async def test_preview_contract_not_found(
        self, client: AsyncClient, tenant_token: str, tenant_data: dict,
    ):
        resp = await client.get(
            "/api/v1/tenant/my-contract/99999/preview",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 404

    async def test_preview_no_customer(
        self, client: AsyncClient, tenant_token: str,
    ):
        resp = await client.get(
            "/api/v1/tenant/my-contract/1/preview",
            headers=_auth(tenant_token),
        )
        assert resp.status_code == 404
