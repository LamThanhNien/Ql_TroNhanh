from pydantic import BaseModel
from datetime import datetime


class RoomCreate(BaseModel):
    room_number: str
    price: float
    area: float | None = None
    description: str | None = None


class RoomUpdate(BaseModel):
    room_number: str | None = None
    price: float | None = None
    area: float | None = None
    description: str | None = None


class RoomResponse(BaseModel):
    room_id: int
    room_number: str
    price: float
    area: float | None = None
    description: str | None = None
    status: int
    created_date: datetime | None = None

    model_config = {"from_attributes": True}


class RoomStatusUpdate(BaseModel):
    status: int
