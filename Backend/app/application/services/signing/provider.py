"""ISignatureProvider — abstraction over CA implementations.

Decouples the bill-signing flow from any specific CA backend, so we can
plug in P12-local (legacy), VNPT SmartCA, Viettel CA, etc. without
touching application logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


PROVIDER_P12_LOCAL = "p12_local"
PROVIDER_VNPT_SMARTCA = "vnpt_smartca"
PROVIDER_VIETTEL_CA = "viettel_ca"
PROVIDER_FPT_ESIGN = "fpt_esign"


@dataclass(frozen=True)
class SigningContext:
    """Input to a signing operation."""

    landlord_account_id: int
    bill_id: int
    document_xml: bytes        # unsigned canonical XML
    document_hash: bytes       # SHA-256 of canonical XML
    document_filename: str
    sign_format: str = "XAdES-BES"


@dataclass(frozen=True)
class SignTransaction:
    """Result (or in-flight state) of a sign request."""

    transaction_id: str        # opaque ID; for sync providers may be empty
    status: str                # "signed" | "pending" | "rejected" | "expired" | "error"
    provider: str
    signed_xml: bytes | None = None
    signature_value: bytes | None = None
    signer_cert_pem: bytes | None = None
    signer_cert_serial: str | None = None
    error: str | None = None

    STATUS_SIGNED = "signed"
    STATUS_PENDING = "pending"
    STATUS_REJECTED = "rejected"
    STATUS_EXPIRED = "expired"
    STATUS_ERROR = "error"


@runtime_checkable
class ISignatureProvider(Protocol):
    """Provider interface — sync (P12) or async (Remote Signing)."""

    name: str

    async def sign(self, ctx: SigningContext) -> SignTransaction:
        """Initiate a signature.

        Sync providers (P12-local) return STATUS_SIGNED immediately with
        signed_xml populated. Async providers (VNPT SmartCA) return
        STATUS_PENDING with a transaction_id; caller polls check_status.
        """
        ...

    async def check_status(self, transaction_id: str) -> SignTransaction:
        """Poll status of a pending transaction. For sync providers this
        is a no-op that returns the cached result."""
        ...
