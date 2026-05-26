from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.entities.landlord_profile import LandlordProfile


class ILandlordProfileRepository(ABC):
    @abstractmethod
    async def get_singleton(self) -> LandlordProfile | None:
        """Return the single landlord profile (system has at most one), or None."""

    @abstractmethod
    async def upsert(self, profile: LandlordProfile) -> LandlordProfile:
        """Insert if no profile exists, else update the existing one. Returns saved entity."""
