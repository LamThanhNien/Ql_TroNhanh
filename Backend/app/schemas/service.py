from pydantic import BaseModel
from datetime import datetime


class ServiceCreate(BaseModel):
    service_name: str
    unit_price: float
    unit: str | None = None
    description: str | None = None


class ServiceUpdate(BaseModel):
    service_name: str | None = None
    unit_price: float | None = None
    unit: str | None = None
    description: str | None = None


class ServiceResponse(BaseModel):
    service_id: int
    service_name: str
    unit_price: float
    unit: str | None = None
    description: str | None = None
    created_date: datetime | None = None

    model_config = {"from_attributes": True}
