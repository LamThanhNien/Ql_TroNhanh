from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class ActivityLog:
    id: int | None
    action: str
    landlord_account_id: int | None = None
    account_id: int | None = None
    username: str | None = None
    actor_role: int | None = None
    impersonated_landlord_id: int | None = None
    target_type: str | None = None
    target_id: int | None = None
    description: str | None = None
    ip_address: str | None = None
    created_date: datetime | None = None
