"""Integration tests for public payment lookup endpoints."""

from datetime import date

import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Bill, BillDetail, Contract, Customer, Payment, Room, SystemConfig


@pytest_asyncio.fixture
async def public_payment_data(db: AsyncSession):
    shared_phone = "0901234567"

    customer_a = Customer(
        full_name="Nguyen Van A",
        phone=shared_phone,
        email="a@test.com",
        cccd="012345678901",
        address="Dia chi A",
    )
    customer_b = Customer(
        full_name="Tran Thi B",
        phone=shared_phone,
        email="b@test.com",
        cccd="012345678902",
        address="Dia chi B",
    )
    customer_other = Customer(
        full_name="Le Van C",
        phone="0911111111",
        email="c@test.com",
        cccd="012345678903",
        address="Dia chi C",
    )
    db.add_all([customer_a, customer_b, customer_other])
    await db.flush()

    room_a = Room(room_number="P101", price=3_000_000, area=20, status=1)
    room_b = Room(room_number="P202", price=3_500_000, area=22, status=1)
    room_other = Room(room_number="P303", price=2_800_000, area=18, status=1)
    db.add_all([room_a, room_b, room_other])
    await db.flush()

    contract_a = Contract(
        customer_id=customer_a.customer_id,
        room_id=room_a.room_id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        deposit=3_000_000,
        status=2,
    )
    contract_b = Contract(
        customer_id=customer_b.customer_id,
        room_id=room_b.room_id,
        start_date=date(2026, 2, 1),
        end_date=date(2026, 12, 31),
        deposit=3_500_000,
        status=2,
    )
    contract_other = Contract(
        customer_id=customer_other.customer_id,
        room_id=room_other.room_id,
        start_date=date(2026, 3, 1),
        end_date=date(2026, 12, 31),
        deposit=2_800_000,
        status=2,
    )
    db.add_all([contract_a, contract_b, contract_other])
    await db.flush()

    unpaid_bill_a = Bill(
        contract_id=contract_a.contract_id,
        month=3,
        year=2026,
        total_amount=4_100_000,
        due_date=date(2026, 3, 15),
        paid=0,
    )
    unpaid_bill_b = Bill(
        contract_id=contract_b.contract_id,
        month=4,
        year=2026,
        total_amount=4_600_000,
        due_date=date(2026, 4, 15),
        paid=0,
    )
    paid_bill = Bill(
        contract_id=contract_a.contract_id,
        month=2,
        year=2026,
        total_amount=3_900_000,
        due_date=date(2026, 2, 15),
        paid=1,
    )
    other_phone_bill = Bill(
        contract_id=contract_other.contract_id,
        month=4,
        year=2026,
        total_amount=3_000_000,
        due_date=date(2026, 4, 18),
        paid=0,
    )
    db.add_all([unpaid_bill_a, unpaid_bill_b, paid_bill, other_phone_bill])
    await db.flush()

    db.add_all(
        [
            BillDetail(
                bill_id=unpaid_bill_a.bill_id,
                type="ROOM",
                description="Tien phong thang 3",
                quantity=1,
                unit_price=3_000_000,
                amount=3_000_000,
            ),
            BillDetail(
                bill_id=unpaid_bill_a.bill_id,
                type="ELECTRIC",
                description="Tien dien",
                quantity=100,
                unit_price=3_500,
                amount=350_000,
            ),
            Payment(
                bill_id=unpaid_bill_a.bill_id,
                amount_paid=500_000,
                payment_method="Chuyen khoan",
                status=0,
            ),
        ]
    )
    await db.flush()

    return {
        "shared_phone": shared_phone,
        "customer_a": customer_a,
        "customer_b": customer_b,
        "room_a": room_a,
        "room_b": room_b,
        "unpaid_bill_a": unpaid_bill_a,
        "unpaid_bill_b": unpaid_bill_b,
        "paid_bill": paid_bill,
        "other_phone_bill": other_phone_bill,
    }


class TestPublicPaymentLookup:
    async def test_search_returns_all_unpaid_bills_for_phone(
        self, client: AsyncClient, public_payment_data: dict,
    ):
        resp = await client.post(
            "/api/v1/public-payments/search",
            json={"phone": public_payment_data["shared_phone"]},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        data = body["data"]
        assert data["phone"] == public_payment_data["shared_phone"]
        assert data["total_unpaid_bills"] == 2
        assert data["total_unpaid_amount"] == 8_700_000
        assert [item["bill_id"] for item in data["bills"]] == [
            public_payment_data["unpaid_bill_b"].bill_id,
            public_payment_data["unpaid_bill_a"].bill_id,
        ]
        assert {item["room_number"] for item in data["bills"]} == {"P101", "P202"}
        assert {item["customer_name"] for item in data["bills"]} == {
            "Nguyen Van A",
            "Tran Thi B",
        }

    async def test_search_accepts_vietnam_phone_variants(
        self, client: AsyncClient, public_payment_data: dict,
    ):
        resp = await client.post(
            "/api/v1/public-payments/search",
            json={"phone": "+84 901 234 567"},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["data"]["total_unpaid_bills"] == 2

    async def test_bill_detail_returns_bill_for_matching_phone(
        self, client: AsyncClient, public_payment_data: dict,
    ):
        bill_id = public_payment_data["unpaid_bill_a"].bill_id

        resp = await client.get(
            f"/api/v1/public-payments/bills/{bill_id}",
            params={"phone": public_payment_data["shared_phone"]},
        )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["bill_id"] == bill_id
        assert data["customer"]["full_name"] == "Nguyen Van A"
        assert data["room"]["room_number"] == "P101"
        assert data["paid"] == 0
        assert len(data["details"]) == 2
        assert data["payments"][0]["amount_paid"] == 500_000

    async def test_bill_detail_rejects_mismatched_phone(
        self, client: AsyncClient, public_payment_data: dict,
    ):
        bill_id = public_payment_data["unpaid_bill_a"].bill_id

        resp = await client.get(
            f"/api/v1/public-payments/bills/{bill_id}",
            params={"phone": "0988888888"},
        )

        assert resp.status_code == 404

    async def test_bill_payment_qr_returns_vietqr_payload(
        self, client: AsyncClient, db: AsyncSession, public_payment_data: dict,
    ):
        db.add(
            SystemConfig(
                bank_short_code="VCB",
                bank_account_number="0123456789",
                bank_account_name="TEST LANDLORD",
            )
        )
        await db.flush()

        bill_id = public_payment_data["unpaid_bill_a"].bill_id
        resp = await client.get(
            f"/api/v1/public-payments/bills/{bill_id}/payment-qr",
            params={"phone": public_payment_data["shared_phone"]},
        )

        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["paid"] is False
        assert "img.vietqr.io" in data["qr_url"]
        assert data["payment_content"] is not None
        assert "P101" in data["payment_content"]
        assert "T03/2026" in data["payment_content"]
