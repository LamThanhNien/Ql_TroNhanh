"""LandlordCertificate repository interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.entities.landlord_certificate import LandlordCertificate


class ILandlordCertificateRepository(ABC):
    @abstractmethod
    async def get_for_account(self, account_id: int) -> LandlordCertificate | None: ...

    @abstractmethod
    async def upsert(self, cert: LandlordCertificate) -> LandlordCertificate: ...

    @abstractmethod
    async def delete(self, account_id: int) -> bool: ...
