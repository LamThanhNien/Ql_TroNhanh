"""
Integration tests for the contract signing flow.

Tests cover:
- OTPService unit tests (generate, hash, verify, expiry)
- Contract entity sign flow (status transitions)
- Full sign → OTP → verify flow via API
- Expired OTP rejection
- Wrong signing order rejection (tenant before landlord)
"""

import pytest
from datetime import date, datetime, timedelta, timezone

from app.models import Account, Customer, Room, Contract
from app.utils.security import hash_password
from app.application.services.otp_service import OTPService
from app.domain.entities.contract import Contract as ContractEntity
from app.domain.exceptions import DomainError


# ─── Unit tests: OTPService ──────────────────────────────────────────────────


class TestOTPService:
    def test_generate_returns_6_digits(self):
        svc = OTPService()
        code = svc.generate()
        assert len(code) == 6
        assert code.isdigit()

    def test_generate_different_each_time(self):
        svc = OTPService()
        codes = {svc.generate() for _ in range(20)}
        assert len(codes) > 1  # at least 2 unique codes in 20 attempts

    def test_hash_and_verify(self):
        svc = OTPService()
        code = "123456"
        hashed = svc.hash_otp(code)
        assert svc.verify_otp(code, hashed) is True

    def test_verify_wrong_code(self):
        svc = OTPService()
        hashed = svc.hash_otp("123456")
        assert svc.verify_otp("654321", hashed) is False

    def test_get_expiry_is_future(self):
        svc = OTPService()
        expiry = svc.get_expiry()
        now = datetime.now(timezone.utc)
        assert expiry > now
        delta = expiry - now
        assert 4 * 60 < delta.total_seconds() < 6 * 60

    def test_create_otp_entity(self):
        svc = OTPService()
        entity = svc.create_otp_entity(account_id=1, contract_id=2, otp_code="999999")
        assert entity.account_id == 1
        assert entity.contract_id == 2
        assert entity.purpose == "contract_sign"
        assert entity.otp_hash is not None
        assert svc.verify_otp("999999", entity.otp_hash) is True


# ─── Unit tests: Contract entity sign flow ────────────────────────────────────


class TestContractEntitySignFlow:
    def _make_contract(self, status=0):
        c = ContractEntity(
            contract_id=1, customer_id=1, room_id=1,
            start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            deposit=1000000, status=status,
        )
        return c

    def test_landlord_sign_from_draft(self):
        c = self._make_contract(status=0)
        c.landlord_sign()
        assert c.status == ContractEntity.STATUS_LANDLORD_SIGNED

    def test_landlord_sign_from_non_draft_raises(self):
        c = self._make_contract(status=2)  # Active
        with pytest.raises(DomainError, match="Draft"):
            c.landlord_sign()

    def test_tenant_sign_from_landlord_signed(self):
        c = self._make_contract(status=1)
        c.tenant_sign()
        assert c.status == ContractEntity.STATUS_ACTIVE
        assert any(hasattr(e, "contract_id") for e in c.events)

    def test_tenant_sign_from_draft_raises(self):
        c = self._make_contract(status=0)
        with pytest.raises(DomainError, match="Landlord"):
            c.tenant_sign()

    def test_is_signable_by_landlord(self):
        assert self._make_contract(status=0).is_signable_by_landlord() is True
        assert self._make_contract(status=1).is_signable_by_landlord() is False
        assert self._make_contract(status=2).is_signable_by_landlord() is False

    def test_is_signable_by_tenant(self):
        assert self._make_contract(status=0).is_signable_by_tenant() is False
        assert self._make_contract(status=1).is_signable_by_tenant() is True
        assert self._make_contract(status=2).is_signable_by_tenant() is False


# ─── Helpers for integration tests ────────────────────────────────────────────


DUMMY_SIGNATURE = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="


async def _create_customer_and_contract(db, customer_account_id: int, room_id: int):
    """Helper: create a customer linked to an account, and a draft contract."""
    customer = Customer(
        full_name="Tenant Customer",
        phone="0123456789",
        account_id=customer_account_id,
    )
    db.add(customer)
    await db.flush()

    contract = Contract(
        customer_id=customer.customer_id,
        room_id=room_id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        deposit=1000000,
        status=0,  # Draft
    )
    db.add(contract)
    await db.flush()
    return customer, contract


async def _create_room(db):
    room = Room(room_number="P101", price=3000000, area=25, status=0)
    db.add(room)
    await db.flush()
    return room


# ─── Integration tests: Full signing flow ─────────────────────────────────────


@pytest.mark.asyncio
async def test_landlord_sign_success(client, db, landlord_user, landlord_token, tenant_user):
    """Landlord can sign a draft contract and receives OTP."""
    room = await _create_room(db)
    _, contract = await _create_customer_and_contract(db, tenant_user.account_id, room.room_id)

    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/sign",
        json={"signature_image": DUMMY_SIGNATURE},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "OTP" in data["message"]


@pytest.mark.asyncio
async def test_landlord_sign_and_verify(client, db, landlord_user, landlord_token, tenant_user):
    """Full flow: landlord signs → gets OTP → verifies OTP → contract status changes."""
    room = await _create_room(db)
    _, contract = await _create_customer_and_contract(db, tenant_user.account_id, room.room_id)

    # Step 1: Sign
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/sign",
        json={"signature_image": DUMMY_SIGNATURE},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 200

    # Step 2: Get OTP from DB (in real flow, sent via SMS)
    from app.infrastructure.database.models.otp_verification import OTPVerificationModel
    from sqlalchemy import select
    result = await db.execute(
        select(OTPVerificationModel)
        .where(OTPVerificationModel.account_id == landlord_user.account_id)
        .where(OTPVerificationModel.contract_id == contract.contract_id)
        .order_by(OTPVerificationModel.created_at.desc())
    )
    otp_record = result.scalars().first()
    assert otp_record is not None

    # We need to find the actual OTP code. Since it's hashed, we'll generate a new one
    # and use it via the resend flow, OR we can use a monkeypatch.
    # For testing, let's use the resend-otp endpoint with a known OTP by monkeypatching.
    import unittest.mock
    with unittest.mock.patch.object(OTPService, 'generate', return_value='123456'):
        # Resend to get a known OTP
        resp = await client.post(
            f"/api/v1/contracts/{contract.contract_id}/resend-otp",
            headers={"Authorization": f"Bearer {landlord_token}"},
        )
        assert resp.status_code == 200

    # Step 3: Verify with known OTP
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/verify-signature",
        json={"otp_code": "123456"},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["data"]["status"] == 1  # LandlordSigned


@pytest.mark.asyncio
async def test_tenant_sign_before_landlord_rejected(client, db, tenant_user, tenant_token, landlord_user):
    """Tenant cannot sign a draft contract — landlord must sign first."""
    room = await _create_room(db)
    _, contract = await _create_customer_and_contract(db, tenant_user.account_id, room.room_id)

    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/sign",
        json={"signature_image": DUMMY_SIGNATURE},
        headers={"Authorization": f"Bearer {tenant_token}"},
    )
    assert resp.status_code == 400
    assert "chủ trọ" in resp.json()["detail"].lower() or "landlord" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_full_sign_flow_landlord_then_tenant(client, db, landlord_user, landlord_token, tenant_user, tenant_token):
    """Full flow: landlord signs+verifies → tenant signs+verifies → contract active."""
    room = await _create_room(db)
    _, contract = await _create_customer_and_contract(db, tenant_user.account_id, room.room_id)

    import unittest.mock

    # Landlord signs
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/sign",
        json={"signature_image": DUMMY_SIGNATURE},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 200

    # Landlord resend with known OTP
    with unittest.mock.patch.object(OTPService, 'generate', return_value='111111'):
        await client.post(
            f"/api/v1/contracts/{contract.contract_id}/resend-otp",
            headers={"Authorization": f"Bearer {landlord_token}"},
        )

    # Landlord verifies
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/verify-signature",
        json={"otp_code": "111111"},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["status"] == 1  # LandlordSigned

    # Tenant signs
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/sign",
        json={"signature_image": DUMMY_SIGNATURE},
        headers={"Authorization": f"Bearer {tenant_token}"},
    )
    assert resp.status_code == 200

    # Tenant resend with known OTP
    with unittest.mock.patch.object(OTPService, 'generate', return_value='222222'):
        await client.post(
            f"/api/v1/contracts/{contract.contract_id}/resend-otp",
            headers={"Authorization": f"Bearer {tenant_token}"},
        )

    # Tenant verifies
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/verify-signature",
        json={"otp_code": "222222"},
        headers={"Authorization": f"Bearer {tenant_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["status"] == 2  # Active


@pytest.mark.asyncio
async def test_expired_otp_rejected(client, db, landlord_user, landlord_token, tenant_user):
    """Expired OTP should be rejected."""
    room = await _create_room(db)
    _, contract = await _create_customer_and_contract(db, tenant_user.account_id, room.room_id)

    import unittest.mock

    # Landlord signs
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/sign",
        json={"signature_image": DUMMY_SIGNATURE},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 200

    # Resend with known OTP but make it expire immediately
    with unittest.mock.patch.object(
        OTPService, 'generate', return_value='999999'
    ), unittest.mock.patch.object(
        OTPService, 'get_expiry', return_value=datetime.utcnow() - timedelta(minutes=1)
    ):
        await client.post(
            f"/api/v1/contracts/{contract.contract_id}/resend-otp",
            headers={"Authorization": f"Bearer {landlord_token}"},
        )

    # Try to verify — should fail because OTP is expired
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/verify-signature",
        json={"otp_code": "999999"},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 400
    assert "hết hạn" in resp.json()["detail"].lower() or "expired" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_wrong_otp_rejected(client, db, landlord_user, landlord_token, tenant_user):
    """Wrong OTP code should be rejected."""
    room = await _create_room(db)
    _, contract = await _create_customer_and_contract(db, tenant_user.account_id, room.room_id)

    # Landlord signs
    await client.post(
        f"/api/v1/contracts/{contract.contract_id}/sign",
        json={"signature_image": DUMMY_SIGNATURE},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )

    # Try wrong OTP
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/verify-signature",
        json={"otp_code": "000000"},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 400
    assert "không đúng" in resp.json()["detail"].lower() or "incorrect" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_signature_status_endpoint(client, db, landlord_user, landlord_token, tenant_user):
    """GET /contracts/{id}/signature-status returns correct status."""
    room = await _create_room(db)
    _, contract = await _create_customer_and_contract(db, tenant_user.account_id, room.room_id)

    resp = await client.get(
        f"/api/v1/contracts/{contract.contract_id}/signature-status",
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["contract_id"] == contract.contract_id
    assert data["landlord_signed"] is False
    assert data["tenant_signed"] is False


@pytest.mark.asyncio
async def test_resend_otp(client, db, landlord_user, landlord_token, tenant_user):
    """Resend OTP endpoint works after initial sign."""
    room = await _create_room(db)
    _, contract = await _create_customer_and_contract(db, tenant_user.account_id, room.room_id)

    # Sign first
    await client.post(
        f"/api/v1/contracts/{contract.contract_id}/sign",
        json={"signature_image": DUMMY_SIGNATURE},
        headers={"Authorization": f"Bearer {landlord_token}"},
    )

    # Resend
    resp = await client.post(
        f"/api/v1/contracts/{contract.contract_id}/resend-otp",
        headers={"Authorization": f"Bearer {landlord_token}"},
    )
    assert resp.status_code == 200
    assert "OTP" in resp.json()["message"]
