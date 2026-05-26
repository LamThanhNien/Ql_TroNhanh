"""OTPVerification domain entity — tracks OTP codes for signature verification."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class OTPVerification:
    otp_id: int | None
    account_id: int
    contract_id: int
    otp_hash: str
    purpose: str = "contract_sign"
    expires_at: datetime | None = None
    used: bool = False
    created_at: datetime | None = None

    def is_expired(self, as_of: datetime | None = None) -> bool:
        if self.expires_at is None:
            return True
        ref = as_of or datetime.now(timezone.utc)
        expires = self.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if ref.tzinfo is None:
            ref = ref.replace(tzinfo=timezone.utc)
        return expires < ref

    def mark_used(self):
        self.used = True
