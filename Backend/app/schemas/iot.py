"""Pydantic schemas for IoT endpoints."""

from pydantic import BaseModel


class IotDeviceResponse(BaseModel):
    device_id: str
    status: str = "Không xác định"
    is_online: bool = False
    last_update: str | None = None
    room_id: int | None = None
    room_number: str | None = None
    label: str | None = None
    service_enabled: bool = False


class IotDeviceDetailResponse(BaseModel):
    device_id: str
    sensor: dict | None = None
    connection: dict | None = None
    cumulative: dict | None = None
    history: list | None = None
    alerts: list | None = None
    room_id: int | None = None
    room_number: str | None = None
    label: str | None = None
    service_enabled: bool = False


class IotDeviceAssign(BaseModel):
    device_id: str
    room_id: int
    label: str | None = None


class IotServiceToggle(BaseModel):
    enabled: bool


class IotCumulativeResponse(BaseModel):
    device_id: str
    cumulative_electricity: float = 0.0
    cumulative_water: float = 0.0
    last_electricity: float = 0.0
    last_water: float = 0.0
    is_online: bool = False
    last_update: str | None = None
    room_id: int | None = None
    room_number: str | None = None


class IotAutoFillRequest(BaseModel):
    month: int
    year: int
    device_id: str | None = None


class IotAutoFillResult(BaseModel):
    room_id: int
    room_number: str
    device_id: str
    electric_start: float
    electric_end: float
    water_start: float
    water_end: float
    status: str  # "created" | "updated" | "skipped"


class IotMappingResponse(BaseModel):
    id: int
    device_id: str
    room_id: int
    room_number: str | None = None
    label: str | None = None
    is_active: bool = True
    service_enabled: bool = True
