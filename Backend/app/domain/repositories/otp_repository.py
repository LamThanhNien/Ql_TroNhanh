"""OTP repository interface."""

from __future__ import annotations

from abc import abstractmethod

from app.domain.entities.otp_verification import OTPVerification
from app.domain.repositories.base import IRepository


class IOTPRepository(IRepository[OTPVerification]):
    @abstractmethod
    async def find_pending(
        self, account_id: int, contract_id: int, purpose: str = "contract_sign"
    ) -> OTPVerification | None:
        """Find the latest unused, non-expired OTP."""
        ...

    @abstractmethod
    async def invalidate_all(self, account_id: int, contract_id: int, purpose: str = "contract_sign") -> None:
        """Mark all existing OTPs for this account+contract as used."""
        ...
