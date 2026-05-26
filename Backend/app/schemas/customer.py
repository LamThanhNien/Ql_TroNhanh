from pydantic import BaseModel
from datetime import datetime, date


class AutoContractData(BaseModel):
    room_id: int
    start_date: date
    end_date: date
    deposit: float = 0


class CustomerCreate(BaseModel):
    full_name: str
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    address: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None
    account_id: int | None = None
    auto_contract: AutoContractData | None = None


class CustomerUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    address: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None


class CustomerResponse(BaseModel):
    customer_id: int
    full_name: str
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    address: str | None = None
    date_of_birth: str | None = None
    gender: str | None = None
    place_of_origin: str | None = None
    permanent_address: str | None = None
    account_id: int | None = None
    created_date: datetime | None = None

    model_config = {"from_attributes": True}
