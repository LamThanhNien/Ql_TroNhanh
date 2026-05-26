"""Resolve a landlord's signature provider from their stored config.

Reads ``LandlordCertificate`` (extended with ``provider_type`` in Phase 4 schema).
For now we only support ``p12_local`` since legacy data uses cert_path + password.
Adding new providers = adding an elif here + an implementation class.
"""

from __future__ import annotations

from app.application.services.signing.provider import (
    PROVIDER_P12_LOCAL,
    PROVIDER_VNPT_SMARTCA,
    ISignatureProvider,
)
from app.application.services.signing.providers.p12_local import (
    P12LocalConfig,
    P12LocalProvider,
)
from app.application.services.signing.providers.vnpt_smartca import (
    VNPTSmartCAConfig,
    VNPTSmartCAProvider,
)
from app.domain.entities.landlord_certificate import LandlordCertificate
from app.domain.exceptions import DomainError


def build_provider(cert: LandlordCertificate) -> ISignatureProvider:
    """Pick the concrete provider based on the cert record."""
    # For now legacy certs have implicit provider_type = p12_local. Once the
    # cert schema is migrated to include provider_type + config_encrypted
    # (per signature spec section 3.3), this function reads those fields.
    provider_type = getattr(cert, "provider_type", PROVIDER_P12_LOCAL) or PROVIDER_P12_LOCAL

    if provider_type == PROVIDER_P12_LOCAL:
        return P12LocalProvider(P12LocalConfig(
            cert_path=cert.cert_path,
            cert_password_encrypted=cert.cert_password_encrypted,
        ))

    if provider_type == PROVIDER_VNPT_SMARTCA:
        config_dict = getattr(cert, "provider_config", {}) or {}
        return VNPTSmartCAProvider(VNPTSmartCAConfig(
            username=config_dict.get("username", ""),
            client_id=config_dict.get("client_id", ""),
            client_secret=config_dict.get("client_secret", ""),
            environment=config_dict.get("environment", "prod"),
        ))

    raise DomainError(f"Provider chữ ký số chưa hỗ trợ: {provider_type}")
