"""Config repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.config import SystemConfig
from app.domain.repositories.base import IRepository


class IConfigRepository(IRepository[SystemConfig]):
    @abstractmethod
    async def get_config(self) -> SystemConfig | None:
        """Get the single system config row."""
        ...
