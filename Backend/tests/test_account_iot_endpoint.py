"""
Tests for PATCH /api/v1/accounts/{account_id}/iot-enabled
and that GET /api/v1/accounts returns iot_enabled in each row.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def landlord_account(landlord_user: Account) -> Account:
    """Alias so test names read naturally."""
    return landlord_user


@pytest.fixture
def admin_account(admin_user: Account) -> Account:
    """Alias so test names read naturally."""
    return admin_user


# ---------------------------------------------------------------------------
# PATCH /{id}/iot-enabled  — admin succeeds
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_patch_iot_enabled_admin_succeeds(
    client: AsyncClient,
    admin_token: str,
    landlord_account: Account,
):
    resp = await client.patch(
        f"/api/v1/accounts/{landlord_account.account_id}/iot-enabled",
        headers=_auth(admin_token),
        json={"iot_enabled": 1},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["iot_enabled"] == 1


@pytest.mark.asyncio
async def test_patch_iot_enabled_turn_off(
    client: AsyncClient,
    admin_token: str,
    landlord_account: Account,
):
    resp = await client.patch(
        f"/api/v1/accounts/{landlord_account.account_id}/iot-enabled",
        headers=_auth(admin_token),
        json={"iot_enabled": 0},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["iot_enabled"] == 0


# ---------------------------------------------------------------------------
# PATCH /{id}/iot-enabled  — landlord is forbidden (role=1, not admin)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_patch_iot_enabled_landlord_forbidden(
    client: AsyncClient,
    landlord_token: str,
    landlord_account: Account,
):
    resp = await client.patch(
        f"/api/v1/accounts/{landlord_account.account_id}/iot-enabled",
        headers=_auth(landlord_token),
        json={"iot_enabled": 1},
    )
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# PATCH /{id}/iot-enabled  — 400 when target is not a landlord
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_patch_iot_enabled_rejects_non_landlord_target(
    client: AsyncClient,
    admin_token: str,
    admin_account: Account,
):
    resp = await client.patch(
        f"/api/v1/accounts/{admin_account.account_id}/iot-enabled",
        headers=_auth(admin_token),
        json={"iot_enabled": 1},
    )
    assert resp.status_code == 400
    assert "chủ trọ" in resp.json()["detail"]


# ---------------------------------------------------------------------------
# GET /accounts  — every row must include iot_enabled
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_accounts_includes_iot_enabled(
    client: AsyncClient,
    admin_token: str,
    admin_user: Account,
):
    resp = await client.get(
        "/api/v1/accounts",
        headers=_auth(admin_token),
    )
    assert resp.status_code == 200
    for row in resp.json()["data"]:
        assert "iot_enabled" in row


# ---------------------------------------------------------------------------
# GET /iot/assignment-status
# TODO: add a test for the "no_landlord" case — requires a fixture that seeds
#       the DB without any landlord account. Currently out of scope.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_assignment_status_disabled_when_landlord_off(
    client: AsyncClient,
    admin_token: str,
    landlord_user: Account,
):
    # turn it off
    await client.patch(
        f"/api/v1/accounts/{landlord_user.account_id}/iot-enabled",
        json={"iot_enabled": 0},
        headers=_auth(admin_token),
    )
    resp = await client.get(
        "/api/v1/iot/assignment-status",
        headers=_auth(admin_token),
    )
    assert resp.status_code == 200
    body = resp.json()["data"]
    assert body["enabled"] is False
    assert body["reason"] == "landlord_disabled"


@pytest.mark.asyncio
async def test_assignment_status_enabled_when_landlord_on(
    client: AsyncClient,
    admin_token: str,
    landlord_user: Account,
):
    await client.patch(
        f"/api/v1/accounts/{landlord_user.account_id}/iot-enabled",
        json={"iot_enabled": 1},
        headers=_auth(admin_token),
    )
    resp = await client.get(
        "/api/v1/iot/assignment-status",
        headers=_auth(admin_token),
    )
    assert resp.status_code == 200
    body = resp.json()["data"]
    assert body["enabled"] is True
    assert body["reason"] is None
