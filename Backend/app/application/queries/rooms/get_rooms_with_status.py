"""Rooms enriched with current tenant + unpaid rent status.

Replaces the previous frontend fan-out (3 separate `page_size=500/1000` calls
into contracts/customers/bills) with a single server-side aggregate.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.application.queries.rooms.get_rooms import GetRoomsQuery
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import BillDetail
from app.domain.entities.contract import Contract
from app.domain.entities.room import Room


@dataclass
class RoomWithStatusView:
    room: Room
    current_tenant_name: str | None
    current_contract_id: int | None
    has_unpaid_rent: bool
    unpaid_rent_amount: float


@dataclass
class GetRoomsWithStatusResult:
    items: list[RoomWithStatusView]
    total: int


def _contract_priority(status: int) -> int:
    """ACTIVE (2) outranks LANDLORD_SIGNED (1); anything else 0."""
    if status == 2:
        return 3
    if status == 1:
        return 2
    return 0


def _pick_current_contract(
    contracts: list[Contract], room_id: int
) -> Contract | None:
    best: Contract | None = None
    for contract in contracts:
        if contract.room_id != room_id:
            continue
        if _contract_priority(contract.status) == 0:
            continue
        if best is None or _contract_priority(contract.status) > _contract_priority(best.status):
            best = contract
    return best


class GetRoomsWithStatusHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetRoomsQuery) -> GetRoomsWithStatusResult:
        filters: dict = {}
        if query.status is not None:
            filters["status"] = query.status
        if query.search:
            filters["search"] = query.search
        if query.min_price is not None:
            filters["min_price"] = query.min_price
        if query.max_price is not None:
            filters["max_price"] = query.max_price

        rooms, total = await self.uow.rooms.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )

        contracts = await self.uow.contracts.find_all_active()

        # Customer name for the picked contract — fetch only the ones we need.
        active_contracts_by_room: dict[int, Contract] = {}
        for room in rooms:
            picked = _pick_current_contract(contracts, room.room_id)
            if picked is not None:
                active_contracts_by_room[room.room_id] = picked

        customer_ids = {c.customer_id for c in active_contracts_by_room.values()}
        customers_by_id: dict[int, str] = {}
        for cid in customer_ids:
            customer = await self.uow.customers.get(cid)
            if customer is not None:
                customers_by_id[cid] = customer.full_name

        # Unpaid bills aggregated per contract — sum only ROOM detail lines so a
        # paid-rent / unpaid-service split doesn't get reported as unpaid rent.
        unpaid_bills, _ = await self.uow.bills.find_unpaid(page=1, page_size=10_000)
        unpaid_room_amount_by_contract: dict[int, float] = {}
        for bill in unpaid_bills:
            room_lines = [d for d in bill.details if d.type == BillDetail.TYPE_ROOM]
            if room_lines:
                amount = sum(d.amount or 0.0 for d in room_lines)
            else:
                amount = bill.total_amount or 0.0
            unpaid_room_amount_by_contract[bill.contract_id] = (
                unpaid_room_amount_by_contract.get(bill.contract_id, 0.0) + amount
            )

        items: list[RoomWithStatusView] = []
        for room in rooms:
            contract = active_contracts_by_room.get(room.room_id)
            if contract is None:
                items.append(RoomWithStatusView(
                    room=room,
                    current_tenant_name=None,
                    current_contract_id=None,
                    has_unpaid_rent=False,
                    unpaid_rent_amount=0.0,
                ))
                continue
            unpaid = unpaid_room_amount_by_contract.get(contract.contract_id, 0.0)
            items.append(RoomWithStatusView(
                room=room,
                current_tenant_name=customers_by_id.get(contract.customer_id),
                current_contract_id=contract.contract_id,
                has_unpaid_rent=unpaid > 0,
                unpaid_rent_amount=unpaid,
            ))

        return GetRoomsWithStatusResult(items=items, total=total)
