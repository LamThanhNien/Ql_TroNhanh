"""Integration tests for /api/v1/requests endpoints with display labels."""

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Customer, Request as RequestModel, Room


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _seed_request(db: AsyncSession):
    customer = Customer(full_name="Nguyen Van Request", phone="0901234567")
    room = Room(room_number="R-501", price=2_500_000, status=1)
    db.add_all([customer, room])
    await db.flush()

    request = RequestModel(
        customer_id=customer.customer_id,
        room_id=room.room_id,
        content="Dieu hoa khong mat",
        status=0,
    )
    db.add(request)
    await db.flush()
    return request, customer, room


class TestRequestsRouter:
    async def test_list_requests_includes_customer_name_and_room_number(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str,
    ):
        request, customer, room = await _seed_request(db)

        response = await client.get("/api/v1/requests", headers=_auth(landlord_token))

        assert response.status_code == 200
        data = response.json()["data"]
        assert data[0]["request_id"] == request.request_id
        assert data[0]["customer_name"] == customer.full_name
        assert data[0]["room_number"] == room.room_number

    async def test_get_request_includes_customer_name_and_room_number(
        self, client: AsyncClient, db: AsyncSession, landlord_token: str,
    ):
        request, customer, room = await _seed_request(db)

        response = await client.get(
            f"/api/v1/requests/{request.request_id}",
            headers=_auth(landlord_token),
        )

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["request_id"] == request.request_id
        assert data["customer_name"] == customer.full_name
        assert data["room_number"] == room.room_number
