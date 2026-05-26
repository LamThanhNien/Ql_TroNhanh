"""Signature value object — immutable signature data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SignatureData:
    image_data: str  # base64 PNG
    signer_id: int
    signer_ip: str
    timestamp: datetime
    otp_hash: str | None = None
    user_agent: str | None = None

    def __post_init__(self):
        if not self.image_data:
            raise ValueError("Signature image data cannot be empty")
        # Limit size to ~500KB base64
        max_size = 500 * 1024 * 4 // 3  # base64 is ~4/3 of raw
        if len(self.image_data) > max_size:
            raise ValueError("Signature image exceeds 500KB limit")
