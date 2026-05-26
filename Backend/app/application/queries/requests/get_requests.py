"""Maintenance request queries + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.request import MaintenanceRequest
from app.domain.exceptions import NotFoundError


@dataclass
class GetRequestsQuery:
    page: int = 1
    page_size: int = 10
    status: int | None = None
    room_id: int | None = None
    customer_id: int | None = None
    search: str | None = None


@dataclass
class GetRequestsResult:
    requests: list[MaintenanceRequest]
    total: int


class GetRequestsHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetRequestsQuery) -> GetRequestsResult:
        filters: dict = {}
        if query.status is not None:
            filters["status"] = query.status
        if query.room_id is not None:
            filters["room_id"] = query.room_id
        if query.customer_id is not None:
            filters["customer_id"] = query.customer_id
        if query.search:
            filters["search"] = query.search
        requests, total = await self.uow.requests.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetRequestsResult(requests=requests, total=total)


@dataclass
class GetRequestQuery:
    request_id: int


class GetRequestHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetRequestQuery) -> MaintenanceRequest:
        request = await self.uow.requests.get(query.request_id)
        if not request:
            raise NotFoundError("Request", query.request_id)
        return request
