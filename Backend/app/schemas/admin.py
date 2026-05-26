"""Admin DTOs — landlord management, impersonate, stats."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class CreateLandlordRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str
    tax_code: str = Field(..., description="Mã số thuế (bắt buộc cho HĐĐT)")
    house_address: str
    phone: str | None = None
    email: EmailStr | None = None
    cccd: str | None = None


class CreateLandlordResponse(BaseModel):
    account_id: int
    username: str
    temp_password: str = Field(..., description="One-time temp password — shown only once")
    must_change_on_first_login: bool = True


class LandlordSummary(BaseModel):
    account_id: int
    username: str
    full_name: str
    tax_code: str | None = None
    house_address: str | None = None
    status: int  # 0=Locked, 1=Active
    room_count: int = 0
    occupied_rate: float = 0.0  # 0..1
    created_date: datetime | None = None
    last_login: datetime | None = None


class LandlordListResponse(BaseModel):
    items: list[LandlordSummary]
    total: int


class LandlordDetailsResponse(BaseModel):
    account_id: int
    username: str
    full_name: str
    tax_code: str | None = None
    house_address: str | None = None
    phone: str | None = None
    email: str | None = None
    status: int
    rooms_total: int
    rooms_occupied: int
    contracts_active: int
    created_date: datetime | None = None


class LockLandlordRequest(BaseModel):
    locked: bool = True
    reason: str | None = None


class ResetPasswordResponse(BaseModel):
    temp_password: str


class ImpersonateResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    impersonate_landlord_id: int
    impersonate_session_id: str
    exits_back_to: str = "/admin"


class AdminStatsResponse(BaseModel):
    total_landlords: int
    total_landlords_active: int
    total_landlords_locked: int
    total_rooms: int
    total_rooms_occupied: int
