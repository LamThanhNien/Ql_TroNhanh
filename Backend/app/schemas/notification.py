from pydantic import BaseModel
from datetime import datetime


class NotificationCreate(BaseModel):
    receiver_id: int
    title: str
    content: str
    type: int = 0
    reference_id: int | None = None


class NotificationBroadcast(BaseModel):
    title: str
    content: str
    type: int = 0
    target: str = "all_tenants"  # all_tenants, all_users


class NotificationResponse(BaseModel):
    notification_id: int
    sender_id: int | None = None
    receiver_id: int
    title: str
    content: str
    type: int
    reference_id: int | None = None
    is_read: bool
    created_date: datetime | None = None

    model_config = {"from_attributes": True}
