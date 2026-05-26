"""Unit tests for ISignatureProvider interface + P12LocalProvider."""

from __future__ import annotations

import pytest

from app.application.services.signing.provider import (
    PROVIDER_P12_LOCAL,
    PROVIDER_VNPT_SMARTCA,
    ISignatureProvider,
    SignTransaction,
    SigningContext,
)
from app.application.services.signing.providers.p12_local import (
    P12LocalConfig,
    P12LocalProvider,
)
from app.application.services.signing.providers.vnpt_smartca import (
    VNPTSmartCAConfig,
    VNPTSmartCAProvider,
)
from app.application.services.signing.provider_factory import build_provider
from app.domain.entities.landlord_certificate import LandlordCertificate


class TestProviderInterface:
    def test_p12_local_satisfies_protocol(self):
        prov = P12LocalProvider(P12LocalConfig(
            cert_path="/non/existent",
            cert_password_encrypted="enc",
        ))
        assert isinstance(prov, ISignatureProvider)
        assert prov.name == PROVIDER_P12_LOCAL

    def test_vnpt_smartca_satisfies_protocol(self):
        prov = VNPTSmartCAProvider(VNPTSmartCAConfig(
            username="123", client_id="cid", client_secret="cs",
        ))
        assert isinstance(prov, ISignatureProvider)
        assert prov.name == PROVIDER_VNPT_SMARTCA


class TestProviderFactory:
    def test_legacy_cert_resolves_to_p12_local(self):
        cert = LandlordCertificate(
            cert_id=1,
            landlord_account_id=10,
            cert_path="/some/path.p12",
            cert_password_encrypted="enc",
        )
        prov = build_provider(cert)
        assert prov.name == PROVIDER_P12_LOCAL


@pytest.mark.asyncio
async def test_p12_local_missing_file_returns_error_tx():
    prov = P12LocalProvider(P12LocalConfig(
        cert_path="/definitely/does/not/exist.p12",
        cert_password_encrypted="invalid_encrypted_blob",
    ))
    tx = await prov.sign(SigningContext(
        landlord_account_id=10,
        bill_id=1,
        document_xml=b"<x/>",
        document_hash=b"\x00" * 32,
        document_filename="x.xml",
    ))
    assert tx.status == SignTransaction.STATUS_ERROR
    assert tx.signed_xml is None
    assert tx.error is not None


@pytest.mark.asyncio
async def test_vnpt_smartca_not_implemented():
    prov = VNPTSmartCAProvider(VNPTSmartCAConfig(
        username="123", client_id="cid", client_secret="cs",
    ))
    with pytest.raises(NotImplementedError):
        await prov.sign(SigningContext(
            landlord_account_id=10,
            bill_id=1,
            document_xml=b"<x/>",
            document_hash=b"\x00" * 32,
            document_filename="x.xml",
        ))
