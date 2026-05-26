"""Account domain entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Account:
    account_id: int | None
    username: str
    password: str
    full_name: str
    role: int  # 0=Admin, 1=Landlord, 2=Tenant
    status: int = 1  # 0=Locked, 1=Active
    phone: str | None = None
    email: str | None = None
    cccd: str | None = None
    must_change_password: int = 1
    iot_enabled: int = 0  # 0=OFF, 1=ON (only meaningful when role=1)
    created_date: datetime | None = None
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)

    ROLE_ADMIN = 0
    ROLE_LANDLORD = 1
    ROLE_TENANT = 2
    STATUS_LOCKED = 0
    STATUS_ACTIVE = 1

    def is_active(self) -> bool:
        return self.status == self.STATUS_ACTIVE

    def is_admin(self) -> bool:
        return self.role == self.ROLE_ADMIN

    def is_landlord(self) -> bool:
        return self.role == self.ROLE_LANDLORD

    def is_tenant(self) -> bool:
        return self.role == self.ROLE_TENANT

    def lock(self):
        self.status = self.STATUS_LOCKED

    def unlock(self):
        self.status = self.STATUS_ACTIVE

    def iot_is_enabled(self) -> bool:
        return self.iot_enabled == 1

    def enable_iot(self) -> None:
        self.iot_enabled = 1

    def disable_iot(self) -> None:
        self.iot_enabled = 0
