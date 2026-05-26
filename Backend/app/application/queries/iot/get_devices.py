"""Queries for IoT device data — merges MQTT service data with room mappings."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.infrastructure.iot.mqtt_service_client import MqttServiceClient


@dataclass
class GetIotDevicesQuery:
    pass


class GetIotDevicesHandler:
    def __init__(self, uow: IUnitOfWork, mqtt_client: MqttServiceClient):
        self.uow = uow
        self.mqtt = mqtt_client

    async def handle(self, _query: GetIotDevicesQuery) -> list[dict]:
        devices = await self.mqtt.list_devices()
        mappings = await self.uow.iot_device_maps.find_all_active()
        mapping_by_device = {m.device_id: m for m in mappings}

        result = []
        for dev in devices:
            device_id = dev.get("device_id", "")
            mapping = mapping_by_device.get(device_id)
            room_number = None
            landlord_account_id = None
            landlord_username = None
            landlord_full_name = None
            if mapping:
                room = await self.uow.rooms.get(mapping.room_id)
                room_number = room.room_number if room else None
                if room and room.landlord_account_id:
                    landlord_account_id = room.landlord_account_id
                    landlord = await self.uow.accounts.get(room.landlord_account_id)
                    if landlord:
                        landlord_username = landlord.username
                        landlord_full_name = landlord.full_name

            result.append({
                "device_id": device_id,
                "status": dev.get("status", "Không xác định"),
                "is_online": dev.get("is_online", False),
                "last_update": dev.get("last_update"),
                "room_id": mapping.room_id if mapping else None,
                "room_number": room_number,
                "landlord_account_id": landlord_account_id,
                "landlord_username": landlord_username,
                "landlord_full_name": landlord_full_name,
                "label": mapping.label if mapping else None,
                "service_enabled": mapping.service_enabled if mapping else False,
            })
        return result


@dataclass
class GetIotDeviceDetailQuery:
    device_id: str


class GetIotDeviceDetailHandler:
    def __init__(self, uow: IUnitOfWork, mqtt_client: MqttServiceClient):
        self.uow = uow
        self.mqtt = mqtt_client

    async def handle(self, query: GetIotDeviceDetailQuery) -> dict | None:
        detail = await self.mqtt.get_device(query.device_id)
        if not detail:
            return None

        cumulative = await self.mqtt.get_cumulative_device(query.device_id)
        mapping_list = await self.uow.iot_device_maps.find_all_active()
        mapping = next((m for m in mapping_list if m.device_id == query.device_id), None)

        room_number = None
        landlord_account_id = None
        landlord_username = None
        landlord_full_name = None
        if mapping:
            room = await self.uow.rooms.get(mapping.room_id)
            room_number = room.room_number if room else None
            if room and room.landlord_account_id:
                landlord_account_id = room.landlord_account_id
                landlord = await self.uow.accounts.get(room.landlord_account_id)
                if landlord:
                    landlord_username = landlord.username
                    landlord_full_name = landlord.full_name

        return {
            "device_id": query.device_id,
            "sensor": detail.get("sensor"),
            "connection": detail.get("connection"),
            "cumulative": cumulative,
            "history": detail.get("history"),
            "alerts": detail.get("sensor", {}).get("alerts") if isinstance(detail.get("sensor"), dict) else None,
            "room_id": mapping.room_id if mapping else None,
            "room_number": room_number,
            "landlord_account_id": landlord_account_id,
            "landlord_username": landlord_username,
            "landlord_full_name": landlord_full_name,
            "label": mapping.label if mapping else None,
            "service_enabled": mapping.service_enabled if mapping else False,
        }
