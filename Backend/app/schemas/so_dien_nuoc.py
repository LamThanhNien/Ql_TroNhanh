from pydantic import BaseModel
from datetime import datetime


class SoDienNuocCreate(BaseModel):
    room_id: int
    month: int
    year: int
    electric_start: float = 0
    electric_end: float = 0
    water_start: float = 0
    water_end: float = 0


class SoDienNuocUpdate(BaseModel):
    """Cập nhật chỉ số. Trong chế độ MANUAL, FE gửi cả start lẫn end.
    Trong chế độ IOT, FE chỉ gửi start để đồng bộ với đồng hồ thực; end do
    IoT/auto-fill quản lý.
    """

    electric_start: float | None = None
    water_start: float | None = None
    electric_end: float | None = None
    water_end: float | None = None


class BulkRecord(BaseModel):
    room_id: int
    electric_start: float = 0
    electric_end: float
    water_start: float = 0
    water_end: float


class SoDienNuocBulk(BaseModel):
    month: int
    year: int
    records: list[BulkRecord]


class SoDienNuocResponse(BaseModel):
    id: int
    room_id: int
    month: int
    year: int
    electric_start: float
    electric_end: float
    water_start: float
    water_end: float
    electric_usage: float | None = None
    water_usage: float | None = None
    created_date: datetime | None = None

    model_config = {"from_attributes": True}
