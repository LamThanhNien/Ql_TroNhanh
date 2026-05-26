"""Account repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.account import Account
from app.domain.repositories.base import IRepository


class IAccountRepository(IRepository[Account]):
    @abstractmethod
    async def find_by_username(self, username: str) -> Account | None: ...

    @abstractmethod
    async def find_by_cccd(self, cccd: str) -> Account | None: ...

    @abstractmethod
    async def find_admin(self) -> Account | None:
        """Return the first admin account (role=0), or None if none exist."""

    @abstractmethod
    async def list_by_role(
        self,
        role: int,
        *,
        search: str | None = None,
        status: int | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[Account], int]: ...
