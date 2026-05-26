"""Contract domain events."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.events.base import DomainEvent


@dataclass
class ContractCreated(DomainEvent):
    contract_id: int = 0
    customer_id: int = 0
    room_id: int = 0


@dataclass
class ContractRenewed(DomainEvent):
    contract_id: int = 0


@dataclass
class ContractTerminated(DomainEvent):
    contract_id: int = 0


@dataclass
class ContractSigned(DomainEvent):
    contract_id: int = 0


@dataclass
class ContractCancelled(DomainEvent):
    contract_id: int = 0
