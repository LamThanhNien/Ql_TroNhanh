from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class RoomImage:
    id: int | None
    room_id: int
    file_name: str
    file_path: str
    is_primary: bool = False
    created_date: datetime | None = None
