"""Base domain event."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class DomainEvent:
    occurred_at: datetime = field(default_factory=datetime.utcnow)
