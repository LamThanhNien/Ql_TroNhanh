"""Helpers to serialize contracts with related customer and room labels."""

from __future__ import annotations

import asyncio

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.contract import Contract


async def serialize_contracts(
    contracts: list[Contract], uow: IUnitOfWork,
) -> list[dict]:
    if not contracts:
        return []

    customer_ids = sorted({contract.customer_id for contract in contracts})
    room_ids = sorted({contract.room_id for contract in contracts})

    customers, rooms = await asyncio.gather(
        asyncio.gather(*(uow.customers.get(customer_id) for customer_id in customer_ids)),
        asyncio.gather(*(uow.rooms.get(room_id) for room_id in room_ids)),
    )

    customer_names = {
        customer_id: customer.full_name if customer else None
        for customer_id, customer in zip(customer_ids, customers)
    }
    room_numbers = {
        room_id: room.room_number if room else None
        for room_id, room in zip(room_ids, rooms)
    }

    return [
        {
            "contract_id": contract.contract_id,
            "customer_id": contract.customer_id,
            "customer_name": customer_names.get(contract.customer_id),
            "room_id": contract.room_id,
            "room_number": room_numbers.get(contract.room_id),
            "start_date": str(contract.start_date),
            "end_date": str(contract.end_date),
            "deposit": contract.deposit,
            "status": contract.status,
            "note": contract.note,
            "tax_mode": getattr(contract, "tax_mode", "LANDLORD_BEARS") or "LANDLORD_BEARS",
            "content_hash": getattr(contract, "content_hash", None),
            "version": getattr(contract, "version", 1),
            "created_date": str(contract.created_date) if contract.created_date else None,
        }
        for contract in contracts
    ]


async def serialize_contract(
    contract: Contract, uow: IUnitOfWork,
) -> dict:
    return (await serialize_contracts([contract], uow))[0]
