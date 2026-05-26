"""Tenant my-roommates query + handler — xem người cùng thuê (same room)."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.customer import Customer
from app.domain.exceptions import NotFoundError


@dataclass
class GetMyRoommatesQuery:
    account_id: int


@dataclass
class RoommateInfo:
    customer_id: int
    full_name: str
    phone_masked: str | None
    gender: str | None
    birth_year: int | None


@dataclass
class MyRoommatesResult:
    room_id: int
    room_number: str
    roommates: list[RoommateInfo] = field(default_factory=list)


def _mask_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) < 5:
        return "***"
    return f"{digits[:3]}***{digits[-2:]}"


def _extract_year(dob: str | None) -> int | None:
    if not dob:
        return None
    for sep in ("-", "/"):
        parts = dob.split(sep)
        for p in parts:
            if len(p) == 4 and p.isdigit():
                return int(p)
    return None


class GetMyRoommatesHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetMyRoommatesQuery) -> MyRoommatesResult:
        customer = await self.uow.customers.find_by_account_id(query.account_id)
        if not customer:
            raise NotFoundError("Customer", query.account_id)

        my_contract = await self.uow.contracts.find_active_by_customer(customer.customer_id)
        if not my_contract:
            raise NotFoundError("Contract", f"active for customer {customer.customer_id}")

        room = await self.uow.rooms.get(my_contract.room_id)
        if not room:
            raise NotFoundError("Room", my_contract.room_id)

        contracts = await self.uow.contracts.find_all_active_by_room(room.room_id)

        roommates: list[RoommateInfo] = []
        seen_customer_ids: set[int] = set()
        for c in contracts:
            if c.customer_id == customer.customer_id:
                continue
            if c.customer_id in seen_customer_ids:
                continue
            seen_customer_ids.add(c.customer_id)

            mate: Customer | None = await self.uow.customers.get(c.customer_id)
            if not mate:
                continue
            roommates.append(RoommateInfo(
                customer_id=mate.customer_id,
                full_name=mate.full_name,
                phone_masked=_mask_phone(mate.phone),
                gender=mate.gender,
                birth_year=_extract_year(mate.date_of_birth),
            ))

        return MyRoommatesResult(
            room_id=room.room_id,
            room_number=room.room_number,
            roommates=roommates,
        )
