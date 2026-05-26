"""
Integration tests for /api/v1/so-dien-nuoc/* (utilities) endpoints.
"""

import pytest
from httpx import AsyncClient
from io import BytesIO
from openpyxl import load_workbook, Workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Room, SoDienNuoc


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _setup_room(db: AsyncSession, room_number: str = "101") -> Room:
    room = Room(room_number=room_number, price=2_000_000, status=0)
    db.add(room)
    await db.flush()
    return room


async def _setup_reading(
    db: AsyncSession,
    room_id: int,
    month: int = 3,
    year: int = 2026,
    electric_start: float = 100,
    electric_end: float = 200,
    water_start: float = 10,
    water_end: float = 20,
) -> SoDienNuoc:
    reading = SoDienNuoc(
        room_id=room_id,
        month=month,
        year=year,
        electric_start=electric_start,
        electric_end=electric_end,
        water_start=water_start,
        water_end=water_end,
    )
    db.add(reading)
    await db.flush()
    return reading


# ---------------------------------------------------------------------------
# POST /api/v1/so-dien-nuoc  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestCreateReading:
    async def test_create_reading_success(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)

        response = await client.post(
            "/api/v1/so-dien-nuoc",
            headers=_auth(landlord_token),
            json={
                "room_id": room.room_id,
                "month": 3,
                "year": 2026,
                "electric_start": 100,
                "electric_end": 250,
                "water_start": 10,
                "water_end": 25,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        data = body["data"]
        assert data["room_id"] == room.room_id
        assert data["electric_start"] == 100
        assert data["electric_end"] == 250
        assert data["electric_usage"] == 150
        assert data["water_usage"] == 15

    async def test_create_reading_admin(
        self, client: AsyncClient, db: AsyncSession, admin_token: str
    ):
        room = await _setup_room(db, "A01")

        response = await client.post(
            "/api/v1/so-dien-nuoc",
            headers=_auth(admin_token),
            json={
                "room_id": room.room_id,
                "month": 3,
                "year": 2026,
                "electric_start": 0,
                "electric_end": 100,
                "water_start": 0,
                "water_end": 10,
            },
        )
        assert response.status_code == 200

    async def test_create_reading_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)

        response = await client.post(
            "/api/v1/so-dien-nuoc",
            headers=_auth(tenant_token),
            json={
                "room_id": room.room_id,
                "month": 3,
                "year": 2026,
                "electric_start": 0,
                "electric_end": 100,
                "water_start": 0,
                "water_end": 10,
            },
        )
        assert response.status_code == 403

    async def test_create_reading_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/so-dien-nuoc",
            json={
                "room_id": 1,
                "month": 3,
                "year": 2026,
                "electric_start": 0,
                "electric_end": 100,
                "water_start": 0,
                "water_end": 10,
            },
        )
        assert response.status_code == 401

    async def test_create_reading_rejects_duplicate(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db, "DUP01")
        await _setup_reading(db, room.room_id, month=3, year=2026)

        response = await client.post(
            "/api/v1/so-dien-nuoc",
            headers=_auth(landlord_token),
            json={
                "room_id": room.room_id,
                "month": 3,
                "year": 2026,
                "electric_start": 0,
                "electric_end": 100,
                "water_start": 0,
                "water_end": 10,
            },
        )
        assert response.status_code == 400
        assert "đã có" in response.json()["detail"].lower()

    async def test_create_reading_with_defaults(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db, "D01")

        response = await client.post(
            "/api/v1/so-dien-nuoc",
            headers=_auth(landlord_token),
            json={
                "room_id": room.room_id,
                "month": 4,
                "year": 2026,
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["electric_start"] == 0
        assert data["electric_end"] == 0
        assert data["water_start"] == 0
        assert data["water_end"] == 0


# ---------------------------------------------------------------------------
# GET /api/v1/so-dien-nuoc  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestListReadings:
    async def test_list_readings(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        await _setup_reading(db, room.room_id, month=3)
        await _setup_reading(db, room.room_id, month=4)

        response = await client.get(
            "/api/v1/so-dien-nuoc", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        body = response.json()
        assert len(body["data"]) == 2

    async def test_list_readings_filter_by_month_year(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        await _setup_reading(db, room.room_id, month=3, year=2026)
        await _setup_reading(db, room.room_id, month=4, year=2026)

        response = await client.get(
            "/api/v1/so-dien-nuoc?month=3&year=2026",
            headers=_auth(landlord_token),
        )
        body = response.json()
        assert all(r["month"] == 3 for r in body["data"])

    async def test_list_readings_filter_by_room(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room1 = await _setup_room(db, "R01")
        room2 = await _setup_room(db, "R02")
        await _setup_reading(db, room1.room_id)
        await _setup_reading(db, room2.room_id)

        response = await client.get(
            f"/api/v1/so-dien-nuoc?room_id={room1.room_id}",
            headers=_auth(landlord_token),
        )
        body = response.json()
        assert all(r["room_id"] == room1.room_id for r in body["data"])

    async def test_list_readings_pagination(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        for m in range(1, 6):
            await _setup_reading(db, room.room_id, month=m)

        response = await client.get(
            "/api/v1/so-dien-nuoc?page=1&page_size=2",
            headers=_auth(landlord_token),
        )
        body = response.json()
        assert len(body["data"]) == 2
        assert body["pagination"]["total_items"] == 5

    async def test_list_readings_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.get(
            "/api/v1/so-dien-nuoc", headers=_auth(tenant_token)
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/v1/so-dien-nuoc/{record_id}  (any authenticated)
# ---------------------------------------------------------------------------

class TestGetReading:
    async def test_get_reading_by_id(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        reading = await _setup_reading(db, room.room_id)

        response = await client.get(
            f"/api/v1/so-dien-nuoc/{reading.id}",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["id"] == reading.id
        assert data["electric_usage"] == 100  # 200 - 100
        assert data["water_usage"] == 10  # 20 - 10

    async def test_get_nonexistent_reading(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/so-dien-nuoc/99999", headers=_auth(landlord_token)
        )
        assert response.status_code == 404

    async def test_get_reading_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/so-dien-nuoc/1")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/so-dien-nuoc/room/{room_id}  (any authenticated)
# ---------------------------------------------------------------------------

class TestGetRoomReadings:
    async def test_get_room_readings(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        await _setup_reading(db, room.room_id, month=1)
        await _setup_reading(db, room.room_id, month=2)
        await _setup_reading(db, room.room_id, month=3)

        response = await client.get(
            f"/api/v1/so-dien-nuoc/room/{room.room_id}",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert len(data) == 3

    async def test_get_room_readings_empty(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)

        response = await client.get(
            f"/api/v1/so-dien-nuoc/room/{room.room_id}",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200
        assert response.json()["data"] == []


# ---------------------------------------------------------------------------
# PUT /api/v1/so-dien-nuoc/{record_id}  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestUpdateReading:
    """PUT chỉ cho phép sửa chỉ số đầu (start) — đồng bộ DB với đồng hồ thực tế."""

    async def test_update_reading_electric_start(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        reading = await _setup_reading(db, room.room_id)

        response = await client.put(
            f"/api/v1/so-dien-nuoc/{reading.id}",
            headers=_auth(landlord_token),
            json={"electric_start": 120},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["electric_start"] == 120
        assert data["electric_end"] == 200  # unchanged
        assert data["electric_usage"] == 80  # 200 - 120

    async def test_update_reading_water_start(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        reading = await _setup_reading(db, room.room_id)

        response = await client.put(
            f"/api/v1/so-dien-nuoc/{reading.id}",
            headers=_auth(landlord_token),
            json={"water_start": 12},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["water_start"] == 12
        assert data["water_end"] == 20  # unchanged
        assert data["water_usage"] == 8  # 20 - 12

    async def test_update_reading_end_fields_apply_in_manual_mode(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        """Trong chế độ MANUAL, FE có thể gửi cả chỉ số cuối để cập nhật."""
        room = await _setup_room(db)
        reading = await _setup_reading(db, room.room_id)

        response = await client.put(
            f"/api/v1/so-dien-nuoc/{reading.id}",
            headers=_auth(landlord_token),
            json={"electric_end": 999, "water_end": 50},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["electric_end"] == 999
        assert data["water_end"] == 50

    async def test_update_nonexistent_reading(
        self, client: AsyncClient, landlord_token: str
    ):
        response = await client.put(
            "/api/v1/so-dien-nuoc/99999",
            headers=_auth(landlord_token),
            json={"electric_start": 999},
        )
        assert response.status_code == 404

    async def test_update_reading_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)
        reading = await _setup_reading(db, room.room_id)

        response = await client.put(
            f"/api/v1/so-dien-nuoc/{reading.id}",
            headers=_auth(tenant_token),
            json={"electric_start": 999},
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# DELETE /api/v1/so-dien-nuoc/{record_id}  (Admin only)
# ---------------------------------------------------------------------------

class TestDeleteReading:
    async def test_delete_reading_admin(
        self, client: AsyncClient, db: AsyncSession, admin_token: str
    ):
        room = await _setup_room(db)
        reading = await _setup_reading(db, room.room_id)

        response = await client.delete(
            f"/api/v1/so-dien-nuoc/{reading.id}",
            headers=_auth(admin_token),
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_delete_nonexistent_reading(
        self, client: AsyncClient, admin_token: str
    ):
        response = await client.delete(
            "/api/v1/so-dien-nuoc/99999", headers=_auth(admin_token)
        )
        assert response.status_code == 404

    async def test_delete_reading_landlord_forbidden(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db)
        reading = await _setup_reading(db, room.room_id)

        response = await client.delete(
            f"/api/v1/so-dien-nuoc/{reading.id}",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 403

    async def test_delete_reading_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession, tenant_token: str
    ):
        room = await _setup_room(db)
        reading = await _setup_reading(db, room.room_id)

        response = await client.delete(
            f"/api/v1/so-dien-nuoc/{reading.id}",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 403


# ---------------------------------------------------------------------------
# POST /api/v1/so-dien-nuoc/bulk  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestBulkCreateReadings:
    async def test_bulk_create_success(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room1 = await _setup_room(db, "B01")
        room2 = await _setup_room(db, "B02")

        response = await client.post(
            "/api/v1/so-dien-nuoc/bulk",
            headers=_auth(landlord_token),
            json={
                "month": 3,
                "year": 2026,
                "records": [
                    {"room_id": room1.room_id, "electric_end": 150, "water_end": 20},
                    {"room_id": room2.room_id, "electric_end": 300, "water_end": 40},
                ],
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert len(body["data"]) == 2
        assert body["data"][0]["electric_start"] == 0

    async def test_bulk_create_accepts_start_and_end_indices(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db, "B03")

        response = await client.post(
            "/api/v1/so-dien-nuoc/bulk",
            headers=_auth(landlord_token),
            json={
                "month": 4,
                "year": 2026,
                "records": [
                    {
                        "room_id": room.room_id,
                        "electric_start": 120,
                        "electric_end": 180,
                        "water_start": 12,
                        "water_end": 18,
                    },
                ],
            },
        )

        assert response.status_code == 200
        data = response.json()["data"][0]
        assert data["electric_start"] == 120
        assert data["electric_end"] == 180
        assert data["electric_usage"] == 60
        assert data["water_start"] == 12
        assert data["water_end"] == 18
        assert data["water_usage"] == 6

    async def test_bulk_create_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.post(
            "/api/v1/so-dien-nuoc/bulk",
            headers=_auth(tenant_token),
            json={
                "month": 3,
                "year": 2026,
                "records": [
                    {"room_id": 1, "electric_end": 100, "water_end": 10},
                ],
            },
        )
        assert response.status_code == 403

    async def test_bulk_create_rejects_duplicate(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room1 = await _setup_room(db, "BD01")
        room2 = await _setup_room(db, "BD02")
        await _setup_reading(db, room1.room_id, month=5, year=2026)

        response = await client.post(
            "/api/v1/so-dien-nuoc/bulk",
            headers=_auth(landlord_token),
            json={
                "month": 5,
                "year": 2026,
                "records": [
                    {"room_id": room1.room_id, "electric_end": 150, "water_end": 20},
                    {"room_id": room2.room_id, "electric_end": 200, "water_end": 30},
                ],
            },
        )
        assert response.status_code == 400
        assert "đã có" in response.json()["detail"].lower()


class TestUtilityExcelImport:
    async def test_import_template_contains_rooms_and_instructions(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room1 = await _setup_room(db, "P101")
        room2 = await _setup_room(db, "P102")

        response = await client.get(
            "/api/v1/so-dien-nuoc/import-template?month=5&year=2026",
            headers=_auth(landlord_token),
        )

        assert response.status_code == 200
        wb = load_workbook(BytesIO(response.content))
        assert "Chi so" in wb.sheetnames
        assert "Huong dan" in wb.sheetnames
        ws = wb["Chi so"]
        assert ws.cell(1, 1).value == "room_id"
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        assert (room1.room_id, "P101", 5, 2026, None, None, None, None) in rows
        assert (room2.room_id, "P102", 5, 2026, None, None, None, None) in rows
        guide_text = " ".join(
            str(cell.value or "") for row in wb["Huong dan"].iter_rows() for cell in row
        )
        assert "electric_end" in guide_text
        assert "water_end" in guide_text

    async def test_import_excel_creates_readings_from_template_columns(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str
    ):
        room = await _setup_room(db, "P201")
        wb = Workbook()
        ws = wb.active
        ws.title = "Chi so"
        ws.append([
            "room_id", "room_number", "month", "year",
            "electric_start", "electric_end", "water_start", "water_end",
        ])
        ws.append([room.room_id, "P201", 6, 2026, 10, 110, 2, 12])
        stream = BytesIO()
        wb.save(stream)
        stream.seek(0)

        response = await client.post(
            "/api/v1/so-dien-nuoc/import-excel",
            headers=_auth(landlord_token),
            files={
                "file": (
                    "utility-import.xlsx",
                    stream.getvalue(),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
        )

        assert response.status_code == 200
        body = response.json()
        assert body["data"]["created"] == 1
        reading = await db.get(SoDienNuoc, body["data"]["records"][0]["id"])
        assert reading.room_id == room.room_id
        assert reading.month == 6
        assert reading.year == 2026
        assert reading.electric_start == 10
        assert reading.electric_end == 110
