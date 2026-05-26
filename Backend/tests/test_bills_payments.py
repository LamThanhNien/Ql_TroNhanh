"""
Integration tests for /api/v1/bills/* and /api/v1/payments/* endpoints,
including the SePay webhook.
"""

import pytest
from datetime import date
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account, Customer, Room, Contract, Bill, Payment, SystemConfig


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _setup_room(db: AsyncSession, room_number: str = "101", price: float = 2_000_000) -> Room:
    room = Room(room_number=room_number, price=price, status=1)
    db.add(room)
    await db.flush()
    return room


async def _setup_customer(db: AsyncSession, full_name: str = "Nguyen Van A") -> Customer:
    customer = Customer(full_name=full_name, phone="0901234567")
    db.add(customer)
    await db.flush()
    return customer


async def _setup_contract(
    db: AsyncSession, customer_id: int, room_id: int, status: int = 2
) -> Contract:
    contract = Contract(
        customer_id=customer_id,
        room_id=room_id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        deposit=1_000_000,
        status=status,
    )
    db.add(contract)
    await db.flush()
    return contract


async def _setup_bill(
    db: AsyncSession, contract_id: int, month: int = 3, year: int = 2026,
    total_amount: float = 2_500_000, paid: int = 0,
) -> Bill:
    bill = Bill(
        contract_id=contract_id,
        month=month,
        year=year,
        total_amount=total_amount,
        paid=paid,
    )
    db.add(bill)
    await db.flush()
    return bill


async def _full_setup(db: AsyncSession, room_number: str = "101"):
    """Create Room -> Customer -> Contract -> return (room, customer, contract)."""
    room = await _setup_room(db, room_number)
    customer = await _setup_customer(db)
    contract = await _setup_contract(db, customer.customer_id, room.room_id)
    return room, customer, contract


# ---------------------------------------------------------------------------
# POST /api/v1/bills  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestCreateBill:
    async def test_create_bill_success(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)

        response = await client.post(
            "/api/v1/bills",
            headers=_auth(landlord_token),
            json={
                "contract_id": contract.contract_id,
                "month": 3,
                "year": 2026,
                "total_amount": 2_500_000,
                "due_date": "2026-03-25",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        data = body["data"]
        assert data["contract_id"] == contract.contract_id
        assert data["month"] == 3
        assert data["year"] == 2026
        assert data["total_amount"] == 2_500_000
        assert data["paid"] == 0

    async def test_create_bill_admin(
        self, client: AsyncClient, db: AsyncSession, admin_token: str
    ):
        room, cust, contract = await _full_setup(db)

        response = await client.post(
            "/api/v1/bills",
            headers=_auth(admin_token),
            json={
                "contract_id": contract.contract_id,
                "month": 4,
                "year": 2026,
                "total_amount": 1_500_000,
            },
        )
        assert response.status_code == 200

    async def test_create_bill_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room, cust, contract = await _full_setup(db)

        response = await client.post(
            "/api/v1/bills",
            headers=_auth(tenant_token),
            json={
                "contract_id": contract.contract_id,
                "month": 3,
                "year": 2026,
                "total_amount": 1_000_000,
            },
        )
        assert response.status_code == 403

    async def test_create_bill_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/bills",
            json={
                "contract_id": 1,
                "month": 3,
                "year": 2026,
                "total_amount": 1_000_000,
            },
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# POST /api/v1/bills/generate  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestGenerateBills:
    async def test_generate_bills_for_month(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        await _full_setup(db, "G01")

        response = await client.post(
            "/api/v1/bills/generate",
            headers=_auth(landlord_token),
            json={"month": 3, "year": 2026},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True

    async def test_generate_bills_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.post(
            "/api/v1/bills/generate",
            headers=_auth(tenant_token),
            json={"month": 3, "year": 2026},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/bills  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestListBills:
    async def test_list_bills(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        await _setup_bill(db, contract.contract_id, month=3, year=2026)
        await _setup_bill(db, contract.contract_id, month=4, year=2026)

        response = await client.get("/api/v1/bills", headers=_auth(landlord_token))
        assert response.status_code == 200
        body = response.json()
        assert len(body["data"]) == 2

    async def test_list_bills_filter_by_month_year(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        await _setup_bill(db, contract.contract_id, month=3, year=2026)
        await _setup_bill(db, contract.contract_id, month=4, year=2026)

        response = await client.get(
            "/api/v1/bills?month=3&year=2026", headers=_auth(landlord_token)
        )
        body = response.json()
        assert all(b["month"] == 3 for b in body["data"])

    async def test_list_bills_filter_by_paid(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        """Filter by paid status — endpoint accepts the param and returns 200."""
        room, cust, contract = await _full_setup(db)
        await _setup_bill(db, contract.contract_id, paid=0)
        await _setup_bill(db, contract.contract_id, month=4, paid=1)

        response = await client.get(
            "/api/v1/bills?paid=0", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_list_bills_pagination(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        for m in range(1, 6):
            await _setup_bill(db, contract.contract_id, month=m)

        response = await client.get(
            "/api/v1/bills?page=1&page_size=2", headers=_auth(landlord_token)
        )
        body = response.json()
        assert len(body["data"]) == 2
        assert body["pagination"]["total_items"] == 5

    async def test_list_bills_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get("/api/v1/bills", headers=_auth(tenant_token))
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/bills/{id}  (any authenticated)
# ---------------------------------------------------------------------------

class TestGetBill:
    async def test_get_bill_by_id(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.get(
            f"/api/v1/bills/{bill.bill_id}", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["bill_id"] == bill.bill_id

    async def test_get_nonexistent_bill(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/bills/99999", headers=_auth(landlord_token)
        )
        assert response.status_code == 404

    async def test_get_bill_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/bills/1")
        assert response.status_code == 401

    async def test_tenant_cannot_get_other_tenant_bill(
        self,
        client: AsyncClient,
        db: AsyncSession,
        tenant_user: Account,
        tenant_token: str,
    ):
        # Tenant owns a different customer profile
        own_customer = Customer(full_name="Tenant Self", account_id=tenant_user.account_id, phone="0900000011")
        db.add(own_customer)
        await db.flush()

        room = await _setup_room(db, "X01")
        other_customer = await _setup_customer(db, "Other Tenant")
        contract = await _setup_contract(db, other_customer.customer_id, room.room_id)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.get(
            f"/api/v1/bills/{bill.bill_id}", headers=_auth(tenant_token)
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/bills/{id}/details  (any authenticated)
# ---------------------------------------------------------------------------

class TestGetBillDetails:
    async def test_get_bill_details(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.get(
            f"/api/v1/bills/{bill.bill_id}/details", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["bill_id"] == bill.bill_id
        assert "payments" in data
        assert "total_paid" in data

    async def test_get_bill_details_nonexistent(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/bills/99999/details", headers=_auth(landlord_token)
        )
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# PUT /api/v1/bills/{id}  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestUpdateBill:
    async def test_update_bill_amount(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.put(
            f"/api/v1/bills/{bill.bill_id}",
            headers=_auth(landlord_token),
            json={"total_amount": 3_000_000},
        )
        assert response.status_code == 200
        assert response.json()["data"]["total_amount"] == 3_000_000

    async def test_update_bill_paid_status(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.put(
            f"/api/v1/bills/{bill.bill_id}",
            headers=_auth(landlord_token),
            json={"paid": 1},
        )
        assert response.status_code == 200
        assert response.json()["data"]["paid"] == 1

    async def test_update_bill_due_date(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.put(
            f"/api/v1/bills/{bill.bill_id}",
            headers=_auth(landlord_token),
            json={"due_date": "2026-04-15"},
        )
        assert response.status_code == 200
        assert "2026-04-15" in response.json()["data"]["due_date"]

    async def test_update_nonexistent_bill(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.put(
            "/api/v1/bills/99999",
            headers=_auth(landlord_token),
            json={"total_amount": 999},
        )
        assert response.status_code == 404

    async def test_update_bill_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.put(
            f"/api/v1/bills/{bill.bill_id}",
            headers=_auth(tenant_token),
            json={"total_amount": 999},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# DELETE /api/v1/bills/{id}  (Admin only)
# ---------------------------------------------------------------------------

class TestDeleteBill:
    async def test_delete_bill_admin(
        self, client: AsyncClient, db: AsyncSession, admin_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.delete(
            f"/api/v1/bills/{bill.bill_id}", headers=_auth(admin_token)
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_delete_nonexistent_bill(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.delete(
            "/api/v1/bills/99999", headers=_auth(admin_token)
        )
        assert response.status_code == 404

    async def test_delete_bill_landlord_forbidden(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.delete(
            f"/api/v1/bills/{bill.bill_id}", headers=_auth(landlord_token)
        )
        assert response.status_code == 403

    async def test_delete_bill_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.delete(
            f"/api/v1/bills/{bill.bill_id}", headers=_auth(tenant_token)
        )
        assert response.status_code == 403


# ===========================================================================
# PAYMENTS
# ===========================================================================

# ---------------------------------------------------------------------------
# POST /api/v1/payments  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestCreatePayment:
    async def test_create_payment_success(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.post(
            "/api/v1/payments",
            headers=_auth(landlord_token),
            json={
                "bill_id": bill.bill_id,
                "amount_paid": 2_500_000,
                "payment_method": "Tien mat",
                "note": "Cash payment",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        data = body["data"]
        assert data["bill_id"] == bill.bill_id
        assert data["amount_paid"] == 2_500_000
        assert data["status"] == 0  # Pending

    async def test_create_payment_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)

        response = await client.post(
            "/api/v1/payments",
            headers=_auth(tenant_token),
            json={
                "bill_id": bill.bill_id,
                "amount_paid": 1_000_000,
            },
        )
        assert response.status_code == 403

    async def test_create_payment_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/payments",
            json={"bill_id": 1, "amount_paid": 1_000_000},
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/payments  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestListPayments:
    async def test_list_payments(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)
        p = Payment(bill_id=bill.bill_id, amount_paid=2_500_000, status=0)
        db.add(p)
        await db.flush()

        response = await client.get("/api/v1/payments", headers=_auth(landlord_token))
        assert response.status_code == 200
        assert len(response.json()["data"]) >= 1

    async def test_list_payments_filter_by_bill(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill1 = await _setup_bill(db, contract.contract_id, month=3)
        bill2 = await _setup_bill(db, contract.contract_id, month=4)
        db.add(Payment(bill_id=bill1.bill_id, amount_paid=1_000_000, status=0))
        db.add(Payment(bill_id=bill2.bill_id, amount_paid=2_000_000, status=0))
        await db.flush()

        response = await client.get(
            f"/api/v1/payments?bill_id={bill1.bill_id}",
            headers=_auth(landlord_token),
        )
        body = response.json()
        assert all(p["bill_id"] == bill1.bill_id for p in body["data"])

    async def test_list_payments_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get("/api/v1/payments", headers=_auth(tenant_token))
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/payments/{id}  (any authenticated)
# ---------------------------------------------------------------------------

class TestGetPayment:
    async def test_get_payment_by_id(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)
        payment = Payment(bill_id=bill.bill_id, amount_paid=2_000_000, status=0)
        db.add(payment)
        await db.flush()

        response = await client.get(
            f"/api/v1/payments/{payment.payment_id}",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200
        assert response.json()["data"]["payment_id"] == payment.payment_id

    async def test_get_nonexistent_payment(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/payments/99999", headers=_auth(landlord_token)
        )
        assert response.status_code == 404

    async def test_tenant_cannot_get_other_tenant_payment(
        self,
        client: AsyncClient,
        db: AsyncSession,
        tenant_user: Account,
        tenant_token: str,
    ):
        # Tenant owns a different customer profile
        own_customer = Customer(full_name="Tenant Self", account_id=tenant_user.account_id, phone="0900000012")
        db.add(own_customer)
        await db.flush()

        room, other_customer, contract = await _full_setup(db, "X02")
        bill = await _setup_bill(db, contract.contract_id)
        payment = Payment(bill_id=bill.bill_id, amount_paid=2_000_000, status=0)
        db.add(payment)
        await db.flush()

        response = await client.get(
            f"/api/v1/payments/{payment.payment_id}",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /api/v1/payments/{id}/confirm  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestConfirmPayment:
    async def test_confirm_payment_success(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)
        payment = Payment(bill_id=bill.bill_id, amount_paid=2_500_000, status=0)
        db.add(payment)
        await db.flush()

        response = await client.patch(
            f"/api/v1/payments/{payment.payment_id}/confirm",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_confirm_payment_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)
        payment = Payment(bill_id=bill.bill_id, amount_paid=1_000_000, status=0)
        db.add(payment)
        await db.flush()

        response = await client.patch(
            f"/api/v1/payments/{payment.payment_id}/confirm",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /api/v1/payments/{id}/cancel  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestCancelPayment:
    async def test_cancel_payment_success(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)
        payment = Payment(bill_id=bill.bill_id, amount_paid=2_500_000, status=0)
        db.add(payment)
        await db.flush()

        response = await client.patch(
            f"/api/v1/payments/{payment.payment_id}/cancel",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_cancel_payment_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room, cust, contract = await _full_setup(db)
        bill = await _setup_bill(db, contract.contract_id)
        payment = Payment(bill_id=bill.bill_id, amount_paid=1_000_000, status=0)
        db.add(payment)
        await db.flush()

        response = await client.patch(
            f"/api/v1/payments/{payment.payment_id}/cancel",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 403


# ===========================================================================
# SePay Webhook  —  POST /api/v1/payments/sepay-webhook
# ===========================================================================

_SEPAY_TOKEN = "test-token-sepay-secret"
_SEPAY_HEADERS = {"Authorization": f"Apikey {_SEPAY_TOKEN}"}


class TestSePayWebhook:
    """
    The SePay webhook endpoint now uses get_uow (same as all other endpoints).
    The conftest already overrides get_uow so all requests share the test
    session — no additional dependency override is needed here.

    Webhook requires ``Authorization: Apikey <token>`` matching
    ``system_config.sepay_webhook_token``. Tests seed the token; happy-path
    tests send the matching header. Auth-rejection tests live below the
    happy-path tests.
    """

    async def _seed_for_webhook(self, db: AsyncSession, room_number: str = "101"):
        """Create SystemConfig + Room + Customer + Contract + unpaid Bill."""
        cfg = SystemConfig(
            bank_short_code="OCB",
            bank_account_number="123456789",
            bank_account_name="NGUYEN VAN A",
            sepay_webhook_token=_SEPAY_TOKEN,
        )
        db.add(cfg)
        room = Room(room_number=room_number, price=2_000_000, status=1)
        db.add(room)
        await db.flush()

        customer = Customer(full_name="Tran B", phone="0909876543")
        db.add(customer)
        await db.flush()

        contract = Contract(
            customer_id=customer.customer_id,
            room_id=room.room_id,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            deposit=1_000_000,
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
        return room, customer, contract, bill

    # -- Successful match --------------------------------------------------

    async def test_webhook_marks_bill_as_paid(
        self, client: AsyncClient, db: AsyncSession
    ):
        room, cust, contract, bill = await self._seed_for_webhook(db, "101")

        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            headers=_SEPAY_HEADERS,
            json={
                "id": 12345,
                "gateway": "OCB",
                "transactionDate": "2026-03-17 10:00:00",
                "accountNumber": "123456789",
                "code": "TXN001",
                "content": "PHONG 101 T03/2026",
                "transferType": "in",
                "transferAmount": 2_500_000,
                "accumulated": 10_000_000,
                "subAccount": None,
                "referenceCode": "REF001",
                "description": "payment",
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert "101" in body["message"]

        # Verify bill is now paid by re-fetching from DB
        from sqlalchemy import select as sa_select
        from app.infrastructure.database.models.bill import Bill as BillModel
        refreshed = (await db.execute(
            sa_select(BillModel).where(BillModel.bill_id == bill.bill_id)
        )).scalar_one()
        assert refreshed.paid == 1

    # -- Content does not match pattern ------------------------------------

    async def test_webhook_no_match_content(
        self, client: AsyncClient, db: AsyncSession
    ):
        await self._seed_for_webhook(db, "201")

        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            headers=_SEPAY_HEADERS,
            json={
                "id": 99,
                "content": "Some random transfer note",
                "transferType": "in",
                "transferAmount": 1_000_000,
            },
        )
        assert response.status_code == 200
        body = response.json()
        # Handler returns Vietnamese: "Nội dung chuyển khoản không đúng định dạng đối chiếu"
        assert body["success"] is True
        assert "định dạng" in body["message"] or "đối chiếu" in body["message"]

    # -- transferType = "out" (ignored) ------------------------------------

    async def test_webhook_ignores_outgoing_transfer(
        self, client: AsyncClient, db: AsyncSession
    ):
        await self._seed_for_webhook(db, "301")

        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            headers=_SEPAY_HEADERS,
            json={
                "id": 100,
                "content": "PHONG 301 T03/2026",
                "transferType": "out",
                "transferAmount": 2_500_000,
            },
        )
        assert response.status_code == 200
        body = response.json()
        # Handler returns Vietnamese: "Đã bỏ qua giao dịch không phải tiền vào"
        assert body["success"] is True
        assert "bỏ qua" in body["message"] or "tiền vào" in body["message"]

    # -- Room not found (valid pattern but unknown room) -------------------

    async def test_webhook_room_not_found(
        self, client: AsyncClient, db: AsyncSession
    ):
        # Don't seed any room
        cfg = SystemConfig(bank_short_code="OCB", sepay_webhook_token=_SEPAY_TOKEN)
        db.add(cfg)
        await db.flush()

        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            headers=_SEPAY_HEADERS,
            json={
                "id": 200,
                "content": "PHONG 999 T03/2026",
                "transferType": "in",
                "transferAmount": 1_000_000,
            },
        )
        assert response.status_code == 200
        body = response.json()
        # Handler returns Vietnamese: "Không tìm thấy phòng 999"
        assert body["success"] is True
        assert "tìm thấy" in body["message"] or "999" in body["message"]

    # -- No content --------------------------------------------------------

    async def test_webhook_no_content(
        self, client: AsyncClient, db: AsyncSession
    ):
        cfg = SystemConfig(bank_short_code="OCB", sepay_webhook_token=_SEPAY_TOKEN)
        db.add(cfg)
        await db.flush()

        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            headers=_SEPAY_HEADERS,
            json={
                "id": 300,
                "content": None,
                "transferType": "in",
                "transferAmount": 500_000,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True

    # -- No unpaid bill for that period ------------------------------------

    async def test_webhook_no_unpaid_bill(
        self, client: AsyncClient, db: AsyncSession
    ):
        room, cust, contract, bill = await self._seed_for_webhook(db, "401")
        # Mark bill as already paid
        bill.paid = 1
        await db.flush()

        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            headers=_SEPAY_HEADERS,
            json={
                "id": 400,
                "content": "PHONG 401 T03/2026",
                "transferType": "in",
                "transferAmount": 2_500_000,
            },
        )
        assert response.status_code == 200
        body = response.json()
        # Handler returns Vietnamese: "Không tìm thấy hóa đơn chưa thanh toán cho kỳ này"
        assert body["success"] is True
        assert "hóa đơn" in body["message"] or "thanh toán" in body["message"]

    # -- Auth: missing/wrong token rejected --------------------------------

    async def test_webhook_rejects_missing_authorization(
        self, client: AsyncClient, db: AsyncSession
    ):
        await self._seed_for_webhook(db, "501")
        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            json={
                "id": 500,
                "content": "PHONG 501 T03/2026",
                "transferType": "in",
                "transferAmount": 2_500_000,
            },
        )
        assert response.status_code == 401

    async def test_webhook_rejects_wrong_token(
        self, client: AsyncClient, db: AsyncSession
    ):
        await self._seed_for_webhook(db, "502")
        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            headers={"Authorization": "Apikey wrong-token"},
            json={
                "id": 510,
                "content": "PHONG 502 T03/2026",
                "transferType": "in",
                "transferAmount": 2_500_000,
            },
        )
        assert response.status_code == 401

    async def test_webhook_rejects_when_token_not_configured(
        self, client: AsyncClient, db: AsyncSession
    ):
        # Config exists but no sepay_webhook_token — fail-closed.
        cfg = SystemConfig(bank_short_code="OCB", sepay_webhook_token=None)
        db.add(cfg)
        await db.flush()

        response = await client.post(
            "/api/v1/payments/sepay-webhook",
            headers={"Authorization": "Apikey anything"},
            json={
                "id": 520,
                "content": "PHONG 503 T03/2026",
                "transferType": "in",
                "transferAmount": 1_000_000,
            },
        )
        assert response.status_code == 503
