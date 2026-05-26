"""Payment domain events."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.events.base import DomainEvent


@dataclass
class PaymentReceived(DomainEvent):
    payment_id: int = 0
    bill_id: int = 0


@dataclass
class PaymentConfirmed(DomainEvent):
    payment_id: int = 0
    bill_id: int = 0


@dataclass
class PaymentCancelled(DomainEvent):
    payment_id: int = 0
    bill_id: int = 0
