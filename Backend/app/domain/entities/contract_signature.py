"""ContractSignature domain entity — records a party's signature on a contract."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class ContractSignature:
    signature_id: int | None
    contract_id: int
    signer_id: int
    signer_role: int  # 1=Landlord, 2=Tenant
    signature_image: str  # base64 PNG
    otp_hash: str | None = None
    otp_verified_at: datetime | None = None
    signer_ip: str | None = None
    signer_user_agent: str | None = None
    signed_at: datetime | None = None

    ROLE_LANDLORD = 1
    ROLE_TENANT = 2

    @property
    def is_verified(self) -> bool:
        return self.otp_verified_at is not None
