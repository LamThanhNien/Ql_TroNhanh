"""Tenant my-room query + handler."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract
from app.domain.entities.room import Room
from app.domain.entities.service import Service
from app.domain.entities.utility_reading import UtilityReading
from app.domain.exceptions import NotFoundError


@dataclass
class GetMyRoomQuery:
    account_id: int


@dataclass
class MyRoomResult:
    room: Room
    contract: Contract
    services: list[Service] = field(default_factory=list)
    current_utility: UtilityReading | None = None


class GetMyRoomHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyRoomQuery) -> MyRoomResult:
        customer = await self.uow.customers.find_by_account_id(query.account_id)
        if not customer:
            raise NotFoundError("Customer", query.account_id)

        contract = await self.uow.contracts.find_active_by_customer(customer.customer_id)
        if not contract:
            raise NotFoundError("Contract", f"active for customer {customer.customer_id}")

        room = await self.uow.rooms.get(contract.room_id)
        if not room:
            raise NotFoundError("Room", contract.room_id)

        # All services
        services = await self.uow.services.list_active_all()

        # Current period utility reading for this room
        today = date.today()
        current_utility = await self.uow.utility_readings.find_by_room_month(
            room.room_id, today.month, today.year,
        )
        if current_utility is None:
            # Fallback: most recent reading available for this room (already ordered desc)
            readings = await self.uow.utility_readings.list_by_room(room.room_id)
            if readings:
                current_utility = readings[0]

        return MyRoomResult(
            room=room,
            contract=contract,
            services=services,
            current_utility=current_utility,
        )
