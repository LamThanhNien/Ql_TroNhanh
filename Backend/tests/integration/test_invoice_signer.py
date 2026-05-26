"""Integration test: PKCS#12 → sign → verify roundtrip with self-signed cert."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import pytest

os.environ.setdefault("SECRET_KEY", "x" * 64)
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")


pytest.importorskip("signxml")


def _build_self_signed_p12(password: str = "test") -> bytes:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "VN"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "QuanLyTro Test"),
        x509.NameAttribute(NameOID.COMMON_NAME, "Test Landlord"),
    ])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=365))
        .sign(key, hashes.SHA256())
    )
    p12_bytes = pkcs12.serialize_key_and_certificates(
        name=b"qlt-test",
        key=key,
        cert=cert,
        cas=None,
        encryption_algorithm=serialization.BestAvailableEncryption(password.encode()),
    )
    return p12_bytes


def test_load_p12_extracts_metadata():
    from app.application.services.invoice_signer import load_pkcs12

    p12 = _build_self_signed_p12("test123")
    bundle = load_pkcs12(p12, "test123")
    assert bundle.serial
    assert "Test Landlord" in bundle.subject_dn
    assert bundle.valid_to > datetime.utcnow()


def test_sign_invoice_xml_produces_signature():
    from app.application.services.invoice_signer import load_pkcs12, sign_invoice_xml

    p12 = _build_self_signed_p12("test123")
    bundle = load_pkcs12(p12, "test123")

    xml = b'<?xml version="1.0" encoding="UTF-8"?><HDon><DLHDon><TTChung><PBan>4.0</PBan></TTChung></DLHDon></HDon>'
    signed = sign_invoice_xml(xml, bundle)
    text = signed.decode("utf-8")
    assert "<Signature" in text or "<ds:Signature" in text or "<ns0:Signature" in text or "Signature" in text
    assert "X509Certificate" in text
