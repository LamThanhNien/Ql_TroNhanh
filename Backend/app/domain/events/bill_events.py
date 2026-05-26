"""Bill domain events."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.events.base import DomainEvent


@dataclass
class BillGenerated(DomainEvent):
    bill_id: int = 0
    contract_id: int = 0


@dataclass
class BillPaid(DomainEvent):
    bill_id: int = 0


@dataclass
class BillOverdue(DomainEvent):
    bill_id: int = 0
