"""Residence declaration repository interfaces."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.residence_declaration import ResidenceDeclaration, ResidenceOccupant
from app.domain.repositories.base import IRepository


class IResidenceDeclarationRepository(IRepository[ResidenceDeclaration]):
    @abstractmethod
    async def get_with_occupants(self, declaration_id: int) -> ResidenceDeclaration | None: ...

    @abstractmethod
    async def find_by_room(self, room_id: int) -> list[ResidenceDeclaration]: ...

    @abstractmethod
    async def find_by_landlord(self, landlord_account_id: int) -> list[ResidenceDeclaration]: ...

    @abstractmethod
    async def find_active_by_customer(self, customer_id: int) -> ResidenceDeclaration | None: ...


class IResidenceOccupantRepository(IRepository[ResidenceOccupant]):
    @abstractmethod
    async def find_by_declaration(self, declaration_id: int) -> list[ResidenceOccupant]: ...
