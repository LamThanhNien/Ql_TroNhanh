from pydantic import BaseModel
from datetime import datetime


class AccountCreate(BaseModel):
    username: str
    password: str | None = None  # defaults to username if not provided
    full_name: str
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    role: int = 2
    status: int = 1


class AccountUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    role: int | None = None
    status: int | None = None


class AccountResponse(BaseModel):
    account_id: int
    username: str
    full_name: str
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    role: int
    status: int
    must_change_password: int = 0
    created_date: datetime | None = None

    model_config = {"from_attributes": True}


class AccountStatusUpdate(BaseModel):
    status: int
