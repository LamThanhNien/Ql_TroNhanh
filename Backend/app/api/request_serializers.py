"""Helpers to serialize maintenance requests with related labels."""

from __future__ import annotations

import asyncio

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.request import MaintenanceRequest


async def serialize_requests(
    requests: list[MaintenanceRequest], uow: IUnitOfWork,
) -> list[dict]:
    if not requests:
        return []

    customer_ids = sorted({request.customer_id for request in requests})
    room_ids = sorted({request.room_id for request in requests})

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
            "request_id": request.request_id,
            "customer_id": request.customer_id,
            "customer_name": customer_names.get(request.customer_id),
            "room_id": request.room_id,
            "room_number": room_numbers.get(request.room_id),
            "content": request.content,
            "status": request.status,
            "response": request.response,
            "created_date": str(request.created_date) if request.created_date else None,
        }
        for request in requests
    ]


async def serialize_request(
    request: MaintenanceRequest, uow: IUnitOfWork,
) -> dict:
    return (await serialize_requests([request], uow))[0]
