"""Config query + handler."""

from __future__ import annotations

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.config import SystemConfig


class GetConfigQuery:
    pass


class GetConfigHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, query: GetConfigQuery) -> SystemConfig | None:
        return await self.uow.config.get_config()
