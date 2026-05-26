"""LandlordCertificate domain entity — PKCS#12 cert metadata for invoice signing."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class LandlordCertificate:
    cert_id: int | None
    landlord_account_id: int
    cert_path: str
    cert_password_encrypted: str
    cert_subject_dn: str | None = None
    cert_issuer_dn: str | None = None
    cert_serial: str | None = None
    cert_valid_from: datetime | None = None
    cert_valid_to: datetime | None = None
    uploaded_at: datetime | None = None

    def is_expired(self, as_of: datetime | None = None) -> bool:
        if not self.cert_valid_to:
            return False
        ref = as_of or datetime.utcnow()
        valid_to = self.cert_valid_to.replace(tzinfo=None) if self.cert_valid_to.tzinfo else self.cert_valid_to
        return valid_to < ref
