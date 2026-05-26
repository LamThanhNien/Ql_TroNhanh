"""OTP service — generate, hash, verify OTP codes."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from app.domain.entities.otp_verification import OTPVerification
from app.utils.security import hash_password, verify_password


class OTPService:
    OTP_LENGTH = 6
    OTP_EXPIRY_MINUTES = 5

    def generate(self) -> str:
        """Generate a 6-digit OTP code using a cryptographically secure RNG."""
        return "".join(secrets.choice("0123456789") for _ in range(self.OTP_LENGTH))

    def hash_otp(self, otp: str) -> str:
        return hash_password(otp)

    def verify_otp(self, otp: str, otp_hash: str) -> bool:
        return verify_password(otp, otp_hash)

    def get_expiry(self) -> datetime:
        return datetime.now(timezone.utc) + timedelta(minutes=self.OTP_EXPIRY_MINUTES)

    def create_otp_entity(self, account_id: int, contract_id: int, otp_code: str) -> OTPVerification:
        return OTPVerification(
            otp_id=None,
            account_id=account_id,
            contract_id=contract_id,
            otp_hash=self.hash_otp(otp_code),
            purpose="contract_sign",
            expires_at=self.get_expiry(),
        )
