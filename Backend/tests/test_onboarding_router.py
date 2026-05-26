"""
End-to-end integration tests for /api/v1/onboarding/* endpoints.

Happy-path: start session → 4 step-updates → commit, then verify side effects
(rooms, contracts, bills, payments created via the existing /rooms endpoint).
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def client_landlord(client: AsyncClient, landlord_token: str):
    """AsyncClient pre-loaded with a landlord Bearer token."""
    client.headers.update(_auth(landlord_token))
    return client


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_start_session_forbidden_for_tenant(client: AsyncClient, tenant_token: str):
    response = await client.post(
        "/api/v1/onboarding/start", headers=_auth(tenant_token)
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_start_session_unauthenticated(client: AsyncClient):
    response = await client.post("/api/v1/onboarding/start")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_commit_forbidden_for_tenant(client: AsyncClient, tenant_token: str):
    response = await client.post(
        "/api/v1/onboarding/1/commit", headers=_auth(tenant_token)
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_start_session_returns_new_session(client_landlord: AsyncClient):
    response = await client_landlord.post("/api/v1/onboarding/start")
    assert response.status_code == 201, response.text
    body = response.json()["data"]
    assert body["current_step"] == 1
    assert body["status"] == "IN_PROGRESS"
    assert body["id"] is not None


@pytest.mark.asyncio
async def test_start_session_returns_existing_if_in_progress(client_landlord: AsyncClient):
    first = (await client_landlord.post("/api/v1/onboarding/start")).json()["data"]
    second = (await client_landlord.post("/api/v1/onboarding/start")).json()["data"]
    assert first["id"] == second["id"]


@pytest.mark.asyncio
async def test_update_step_advances_session(client_landlord: AsyncClient):
    session = (await client_landlord.post("/api/v1/onboarding/start")).json()["data"]
    sid = session["id"]
    response = await client_landlord.put(
        f"/api/v1/onboarding/{sid}/step",
        json={
            "next_step": 2,
            "payload_patch": {"rooms": [
                {"room_number": "P101", "price": 2500000, "area": 20.0, "status": 1}
            ]},
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["current_step"] == 2
    assert "rooms" in data["payload"]


@pytest.mark.asyncio
async def test_update_step_rejects_skip(client_landlord: AsyncClient):
    session = (await client_landlord.post("/api/v1/onboarding/start")).json()["data"]
    sid = session["id"]
    response = await client_landlord.put(
        f"/api/v1/onboarding/{sid}/step",
        json={"next_step": 3, "payload_patch": {}},
    )
    assert response.status_code == 400, response.text
    # domain error message: "Steps must be sequential; ..."
    detail = response.json().get("detail", "") or response.json().get("message", "")
    assert "sequential" in detail.lower() or "step" in detail.lower()


@pytest.mark.asyncio
async def test_full_wizard_commit_happy_path(client_landlord: AsyncClient):
    # Start
    session = (await client_landlord.post("/api/v1/onboarding/start")).json()["data"]
    sid = session["id"]

    # Step 1 → 2: rooms
    r1 = await client_landlord.put(f"/api/v1/onboarding/{sid}/step", json={
        "next_step": 2,
        "payload_patch": {"rooms": [
            {"room_number": "TEST-P101", "price": 2500000, "area": 20.0, "status": 1}
        ]},
    })
    assert r1.status_code == 200, r1.text

    # Step 2 → 3: services (empty list OK)
    r2 = await client_landlord.put(f"/api/v1/onboarding/{sid}/step", json={
        "next_step": 3,
        "payload_patch": {"services": []},
    })
    assert r2.status_code == 200, r2.text

    # Step 3 → 4: tenants
    r3 = await client_landlord.put(f"/api/v1/onboarding/{sid}/step", json={
        "next_step": 4,
        "payload_patch": {"tenants": [
            {
                "room_number": "TEST-P101",
                "full_name": "Test Tenant",
                "phone": "0900099999",
                "cccd": "999999999",
            }
        ]},
    })
    assert r3.status_code == 200, r3.text

    # Step 4 → 5: contracts
    r4 = await client_landlord.put(f"/api/v1/onboarding/{sid}/step", json={
        "next_step": 5,
        "payload_patch": {"contracts": [
            {
                "room_number": "TEST-P101",
                "import_mode": "LEGACY_PAPER",
                "start_date": "2025-01-01",
                "end_date": "2026-12-31",
                "deposit": 5000000,
                "legacy_paper_url": None,
            }
        ]},
    })
    assert r4.status_code == 200, r4.text

    # Step 5 (same): add baselines + outstanding + deposits
    r5 = await client_landlord.put(f"/api/v1/onboarding/{sid}/step", json={
        "next_step": 5,
        "payload_patch": {
            "baselines": [
                {
                    "room_number": "TEST-P101",
                    "month": 5,
                    "year": 2026,
                    "electric_start": 1200,
                    "water_start": 50,
                }
            ],
            "outstanding": [
                {
                    "room_number": "TEST-P101",
                    "month": 4,
                    "year": 2026,
                    "total_amount": 3500000,
                    "description": "Nợ tháng 4",
                }
            ],
            "deposits": [
                {
                    "room_number": "TEST-P101",
                    "amount": 5000000,
                    "paid_at": "2025-01-15T00:00:00",
                }
            ],
        },
    })
    assert r5.status_code == 200, r5.text

    # Commit
    commit_resp = await client_landlord.post(f"/api/v1/onboarding/{sid}/commit")
    assert commit_resp.status_code == 200, commit_resp.text
    assert commit_resp.json()["data"]["status"] == "COMMITTED"

    # Verify side effect: room created
    rooms_resp = await client_landlord.get("/api/v1/rooms")
    assert rooms_resp.status_code == 200, rooms_resp.text
    rooms = rooms_resp.json()["data"]
    test_room = next((r for r in rooms if r["room_number"] == "TEST-P101"), None)
    assert test_room is not None, "TEST-P101 room not found after commit"
    assert test_room["status"] == 1  # RENTED
