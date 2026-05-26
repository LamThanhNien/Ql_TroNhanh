"""
Integration tests for /api/v1/rooms/* endpoints.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import Account
from app.models.room import Room


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _create_room(db: AsyncSession, room_number: str = "101", price: float = 2_000_000.0) -> Room:
    room = Room(room_number=room_number, price=price, status=0)
    db.add(room)
    await db.flush()
    return room


# ---------------------------------------------------------------------------
# GET /api/v1/rooms  (Admin / Landlord only)
# ---------------------------------------------------------------------------

class TestListRooms:
    async def test_list_rooms_landlord(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        await _create_room(db, "A01")
        await _create_room(db, "A02")

        response = await client.get("/api/v1/rooms", headers=_auth(landlord_token))
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert len(body["data"]) == 2

    async def test_list_rooms_admin(
        self, client: AsyncClient, db: AsyncSession, admin_token: str
    ):
        await _create_room(db, "B01")
        response = await client.get("/api/v1/rooms", headers=_auth(admin_token))
        assert response.status_code == 200

    async def test_list_rooms_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get("/api/v1/rooms", headers=_auth(tenant_token))
        assert response.status_code == 403

    async def test_list_rooms_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/rooms")
        assert response.status_code == 401

    async def test_list_rooms_filter_by_status(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        await _create_room(db, "C01")  # status=0 (Empty)
        rented = Room(room_number="C02", price=1_500_000, status=1)
        db.add(rented)
        await db.flush()

        response = await client.get("/api/v1/rooms?status=0", headers=_auth(landlord_token))
        assert response.status_code == 200
        rooms = response.json()["data"]
        assert all(r["status"] == 0 for r in rooms)

    async def test_list_rooms_filter_by_price_range(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        await _create_room(db, "D01", price=1_000_000)
        await _create_room(db, "D02", price=3_000_000)

        response = await client.get(
            "/api/v1/rooms?min_price=2000000&max_price=4000000",
            headers=_auth(landlord_token),
        )
        rooms = response.json()["data"]
        assert all(r["price"] >= 2_000_000 for r in rooms)

    async def test_list_rooms_search_by_number(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        await _create_room(db, "MATCH01")
        await _create_room(db, "OTHER99")

        response = await client.get(
            "/api/v1/rooms?search=MATCH", headers=_auth(landlord_token)
        )
        rooms = response.json()["data"]
        assert len(rooms) == 1
        assert rooms[0]["room_number"] == "MATCH01"

    async def test_list_rooms_pagination(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        for i in range(5):
            await _create_room(db, f"PAG{i:02d}")

        response = await client.get(
            "/api/v1/rooms?page=1&page_size=2", headers=_auth(landlord_token)
        )
        body = response.json()
        assert len(body["data"]) == 2
        assert body["pagination"]["total_items"] == 5
        assert body["pagination"]["total_pages"] == 3


# ---------------------------------------------------------------------------
# GET /api/v1/rooms/available
# ---------------------------------------------------------------------------

class TestListAvailableRooms:
    async def test_returns_only_empty_rooms(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        await _create_room(db, "E01")  # Empty
        rented = Room(room_number="E02", price=1_500_000, status=1)
        db.add(rented)
        await db.flush()

        response = await client.get(
            "/api/v1/rooms/available", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        rooms = response.json()["data"]
        assert all(r["status"] == 0 for r in rooms)
        assert len(rooms) == 1

    async def test_available_rooms_tenant_can_access(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        await _create_room(db, "F01")
        response = await client.get(
            "/api/v1/rooms/available", headers=_auth(tenant_token)
        )
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# GET /api/v1/rooms/{room_id}
# ---------------------------------------------------------------------------

class TestGetRoom:
    async def test_get_existing_room(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _create_room(db, "G01", price=2_500_000)

        response = await client.get(
            f"/api/v1/rooms/{room.room_id}", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["room_number"] == "G01"
        assert data["price"] == 2_500_000

    async def test_get_nonexistent_room(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/rooms/99999", headers=_auth(landlord_token)
        )
        assert response.status_code == 404

    async def test_get_room_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/rooms/1")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# POST /api/v1/rooms
# ---------------------------------------------------------------------------

class TestCreateRoom:
    async def test_create_room_success(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.post(
            "/api/v1/rooms",
            headers=_auth(landlord_token),
            json={"room_number": "H01", "price": 1_800_000},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["room_number"] == "H01"
        assert data["price"] == 1_800_000
        assert data["status"] == 0

    async def test_create_room_with_all_fields(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.post(
            "/api/v1/rooms",
            headers=_auth(landlord_token),
            json={
                "room_number": "H02",
                "price": 2_000_000,
                "area": 25.5,
                "description": "Nice room",
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["area"] == 25.5
        assert data["description"] == "Nice room"
        assert "address" not in data

    async def test_create_room_duplicate_number(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        await _create_room(db, "DUPE01")

        response = await client.post(
            "/api/v1/rooms",
            headers=_auth(landlord_token),
            json={"room_number": "DUPE01", "price": 1_500_000},
        )
        assert response.status_code == 400

    async def test_create_room_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.post(
            "/api/v1/rooms",
            headers=_auth(tenant_token),
            json={"room_number": "I01", "price": 1_000_000},
        )
        assert response.status_code == 403

    async def test_create_room_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/rooms",
            json={"room_number": "J01", "price": 1_000_000},
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PUT /api/v1/rooms/{room_id}
# ---------------------------------------------------------------------------

class TestUpdateRoom:
    async def test_update_room_price(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _create_room(db, "K01", price=1_000_000)

        response = await client.put(
            f"/api/v1/rooms/{room.room_id}",
            headers=_auth(landlord_token),
            json={"price": 2_000_000},
        )
        assert response.status_code == 200
        assert response.json()["data"]["price"] == 2_000_000

    async def test_update_room_description(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _create_room(db, "K02")

        response = await client.put(
            f"/api/v1/rooms/{room.room_id}",
            headers=_auth(landlord_token),
            json={"description": "Updated description"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["description"] == "Updated description"

    async def test_update_room_ignores_address_field_in_response(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _create_room(db, "K03")

        response = await client.put(
            f"/api/v1/rooms/{room.room_id}",
            headers=_auth(landlord_token),
            json={"description": "No address anymore"},
        )
        assert response.status_code == 200
        assert "address" not in response.json()["data"]

    async def test_update_nonexistent_room(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.put(
            "/api/v1/rooms/99999",
            headers=_auth(landlord_token),
            json={"price": 999},
        )
        assert response.status_code == 404

    async def test_update_room_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _create_room(db, "L01")
        response = await client.put(
            f"/api/v1/rooms/{room.room_id}",
            headers=_auth(tenant_token),
            json={"price": 999},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# DELETE /api/v1/rooms/{room_id}  (Admin only)
# ---------------------------------------------------------------------------

class TestDeleteRoom:
    async def test_delete_room_admin_success(
        self, client: AsyncClient, db: AsyncSession, admin_token: str
    ):
        room = await _create_room(db, "M01")

        response = await client.delete(
            f"/api/v1/rooms/{room.room_id}", headers=_auth(admin_token)
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_delete_nonexistent_room(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.delete(
            "/api/v1/rooms/99999", headers=_auth(admin_token)
        )
        assert response.status_code == 404

    async def test_delete_room_landlord_forbidden(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _create_room(db, "N01")
        response = await client.delete(
            f"/api/v1/rooms/{room.room_id}", headers=_auth(landlord_token)
        )
        assert response.status_code == 403


class TestRoomImages:
    async def test_upload_images_and_manage_primary(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _create_room(db, "IMG01")

        first = await client.post(
            f"/api/v1/rooms/{room.room_id}/images",
            headers=_auth(landlord_token),
            files={"file": ("main.jpg", b"main-image", "image/jpeg")},
        )
        assert first.status_code == 200
        first_data = first.json()["data"]
        assert len(first_data) == 1
        assert first_data[0]["is_primary"] is True

        second = await client.post(
            f"/api/v1/rooms/{room.room_id}/images",
            headers=_auth(landlord_token),
            files={"file": ("secondary.jpg", b"secondary-image", "image/jpeg")},
        )
        assert second.status_code == 200
        second_data = second.json()["data"]
        assert len(second_data) == 2
        assert sum(1 for image in second_data if image["is_primary"]) == 1

        secondary_image = next(
            image for image in second_data if image["file_name"] == "secondary.jpg"
        )
        promote = await client.patch(
            f"/api/v1/rooms/{room.room_id}/images/{secondary_image['image_id']}/primary",
            headers=_auth(landlord_token),
        )
        assert promote.status_code == 200
        promoted_data = promote.json()["data"]
        promoted = next(
            image for image in promoted_data if image["image_id"] == secondary_image["image_id"]
        )
        assert promoted["is_primary"] is True
        assert sum(1 for image in promoted_data if image["is_primary"]) == 1

        delete = await client.delete(
            f"/api/v1/rooms/{room.room_id}/images/{secondary_image['image_id']}",
            headers=_auth(landlord_token),
        )
        assert delete.status_code == 200
        remaining = delete.json()["data"]
        assert len(remaining) == 1
        assert remaining[0]["is_primary"] is True


# ---------------------------------------------------------------------------
# PATCH /api/v1/rooms/{room_id}/status
# ---------------------------------------------------------------------------

class TestUpdateRoomStatus:
    async def test_set_room_to_rented(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _create_room(db, "O01")  # status=0 (Empty)

        response = await client.patch(
            f"/api/v1/rooms/{room.room_id}/status",
            headers=_auth(landlord_token),
            json={"status": 1},
        )
        assert response.status_code == 200

    async def test_set_room_to_maintenance(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _create_room(db, "O02")

        response = await client.patch(
            f"/api/v1/rooms/{room.room_id}/status",
            headers=_auth(landlord_token),
            json={"status": 2},
        )
        assert response.status_code == 200

    async def test_update_status_nonexistent_room(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.patch(
            "/api/v1/rooms/99999/status",
            headers=_auth(landlord_token),
            json={"status": 1},
        )
        assert response.status_code == 404
