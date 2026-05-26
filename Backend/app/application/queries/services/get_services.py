"""Service queries + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.service import Service
from app.domain.exceptions import NotFoundError


@dataclass
class GetServicesQuery:
    page: int = 1
    page_size: int = 10
    search: str | None = None


@dataclass
class GetServicesResult:
    services: list[Service]
    total: int


class GetServicesHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetServicesQuery) -> GetServicesResult:
        filters: dict = {}
        if query.search:
            filters["search"] = query.search
        services, total = await self.uow.services.list(
            filters=filters, page=query.page, page_size=query.page_size,
        )
        return GetServicesResult(services=services, total=total)


@dataclass
class GetServiceQuery:
    service_id: int


class GetServiceHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetServiceQuery) -> Service:
        service = await self.uow.services.get(query.service_id)
        if not service:
            raise NotFoundError("Service", query.service_id)
        return service
