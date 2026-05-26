"""Tenants currently linked to a room via active contracts."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GetRoomTenantsQuery:
    room_id: int


@dataclass
class RoomTenantView:
    contract_id: int
    customer_id: int
    full_name: str
    phone: str | None
    cccd: str | None
    status: int  # contract status (1=LANDLORD_SIGNED, 2=ACTIVE)


class GetRoomTenantsHandler:
    def __init__(self, uow):
        self.uow = uow

    async def handle(self, query: GetRoomTenantsQuery) -> list[RoomTenantView]:
        contracts = await self.uow.contracts.find_all_active_by_room(query.room_id)
        rendered: list[RoomTenantView] = []
        for contract in contracts:
            if contract.status not in (1, 2):
                continue
            customer = await self.uow.customers.get(contract.customer_id)
            if customer is None:
                continue
            rendered.append(RoomTenantView(
                contract_id=contract.contract_id,
                customer_id=contract.customer_id,
                full_name=customer.full_name,
                phone=customer.phone,
                cccd=customer.cccd,
                status=contract.status,
            ))
        return rendered
