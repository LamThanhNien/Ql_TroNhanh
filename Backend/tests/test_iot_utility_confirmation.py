from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_mqtt_client
from app.application.commands.iot.auto_fill_readings import (
    AutoFillReadingsCommand,
    AutoFillReadingsHandler,
)
from app.infrastructure.database.models.iot_device_map import IotDeviceMapModel
from app.models import Room, SoDienNuoc


class FakeMqttClient:
    async def get_period_delta(self, device_id: str, start_time: str, end_time: str):
        return {"electricity_delta_sum": 42, "water_delta_sum": 7}


class FailingMqttClient:
    async def get_cumulative_all(self):
        raise RuntimeError("mqtt offline")


async def test_iot_auto_fill_marks_reading_pending_confirmation(
    db: AsyncSession, uow
):
    room = Room(room_number="IOT101", price=2_000_000, status=1)
    db.add(room)
    await db.flush()
    db.add(IotDeviceMapModel(device_id="dev-101", room_id=room.room_id, is_active=True))
    await db.flush()

    result = await AutoFillReadingsHandler(uow, FakeMqttClient()).handle(
        AutoFillReadingsCommand(month=5, year=2026)
    )

    assert len(result) == 1
    reading = await uow.utility_readings.find_by_room_month(room.room_id, 5, 2026)
    assert reading.source == "IOT"
    assert reading.confirmation_status == "PENDING_CONFIRM"
    assert reading.confirmed_at is None


async def test_confirm_iot_reading_marks_reading_confirmed(
    client, db: AsyncSession, landlord_token: str
):
    room = Room(room_number="IOT102", price=2_000_000, status=1)
    db.add(room)
    await db.flush()
    reading = SoDienNuoc(
        room_id=room.room_id,
        month=5,
        year=2026,
        electric_start=0,
        electric_end=42,
        water_start=0,
        water_end=7,
        source="IOT",
        confirmation_status="PENDING_CONFIRM",
    )
    db.add(reading)
    await db.flush()

    response = await client.patch(
        f"/api/v1/so-dien-nuoc/{reading.id}/confirm-iot",
        headers={"Authorization": f"Bearer {landlord_token}"},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["source"] == "IOT"
    assert data["confirmation_status"] == "CONFIRMED"
    assert data["confirmed_at"] is not None


async def test_cumulative_returns_empty_payload_when_mqtt_is_offline(
    client, landlord_token: str
):
    from app.main import app

    app.dependency_overrides[get_mqtt_client] = lambda: FailingMqttClient()
    response = await client.get(
        "/api/v1/iot/cumulative",
        headers={"Authorization": f"Bearer {landlord_token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["data"] == []
