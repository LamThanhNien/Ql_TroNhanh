from pydantic import BaseModel
from datetime import datetime


class RequestCreate(BaseModel):
    room_id: int
    content: str


class RequestUpdate(BaseModel):
    content: str | None = None
    response: str | None = None
    status: int | None = None


class RequestStatusUpdate(BaseModel):
    status: int
    response: str | None = None


class RequestResponse(BaseModel):
    request_id: int
    customer_id: int
    room_id: int
    content: str
    status: int
    response: str | None = None
    created_date: datetime | None = None

    model_config = {"from_attributes": True}
