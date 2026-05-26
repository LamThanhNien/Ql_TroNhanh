"""XAdES-BES enveloped XML signing for e-invoices.

Reads PKCS#12 (.p12/.pfx) cert + decrypts password, then signs the XML payload
with ``signxml.xades.XAdESSigner`` enveloped under the ``HDon`` root. The
signed XML — verbatim bytes — is what gets stored in ``bills.xml_content``.

Verification path (separate module): re-canonicalize stored XML and re-verify
against the embedded ``X509Certificate`` block. No network access is needed,
no GDT API. The signature alone is what tax authority recognizes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.hazmat.primitives.serialization import (
    BestAvailableEncryption,
    Encoding,
    PrivateFormat,
    NoEncryption,
)
from cryptography.x509 import Certificate
from lxml import etree


@dataclass
class CertBundle:
    private_key: Any
    certificate: Certificate
    extra_certs: list[Certificate]
    serial: str
    subject_dn: str
    issuer_dn: str
    valid_from: datetime
    valid_to: datetime


def load_pkcs12(p12_bytes: bytes, password: str) -> CertBundle:
    pw = password.encode("utf-8") if password else None
    key, cert, addl = pkcs12.load_key_and_certificates(p12_bytes, pw)
    if cert is None or key is None:
        raise ValueError("PKCS#12 file is missing certificate or private key")
    return CertBundle(
        private_key=key,
        certificate=cert,
        extra_certs=list(addl or []),
        serial=format(cert.serial_number, "x"),
        subject_dn=cert.subject.rfc4514_string(),
        issuer_dn=cert.issuer.rfc4514_string(),
        valid_from=cert.not_valid_before_utc.replace(tzinfo=None) if hasattr(cert, "not_valid_before_utc") else cert.not_valid_before,
        valid_to=cert.not_valid_after_utc.replace(tzinfo=None) if hasattr(cert, "not_valid_after_utc") else cert.not_valid_after,
    )


def sign_invoice_xml(unsigned_xml: bytes, bundle: CertBundle) -> bytes:
    """Sign with XAdES-BES enveloped under root. Returns canonical XML bytes."""
    # Lazy import: signxml pulls in heavy lxml/xmlsec helpers at import time.
    from signxml.xades import XAdESSigner

    # signxml needs an unencrypted PEM key string + PEM cert string.
    key_pem = bundle.private_key.private_bytes(
        encoding=Encoding.PEM,
        format=PrivateFormat.PKCS8,
        encryption_algorithm=NoEncryption(),
    )
    cert_pem = bundle.certificate.public_bytes(Encoding.PEM)

    root = etree.fromstring(unsigned_xml)

    signer = XAdESSigner(
        signature_policy=None,
        claimed_roles=["Người bán"],
    )
    signed_root = signer.sign(
        root,
        key=key_pem,
        cert=cert_pem,
    )
    return etree.tostring(signed_root, xml_declaration=True, encoding="UTF-8", standalone=True)


def verify_invoice_xml(signed_xml: bytes) -> dict:
    """Verify the embedded XAdES-BES signature.

    Returns ``{"valid": bool, "signer_cert_serial": str|None, "error": str|None}``.
    """
    try:
        from signxml.xades import XAdESVerifier

        verifier = XAdESVerifier()
        result = verifier.verify(signed_xml, x509_cert=None, require_x509=True)
        cert = result.signed_xml  # signxml stores cert in result.signing_cert
        serial = None
        try:
            from signxml import XMLVerifier as _XMLVerifier  # noqa: F401
            if hasattr(result, "signing_cert") and result.signing_cert is not None:
                serial = format(result.signing_cert.serial_number, "x")
        except Exception:
            pass
        return {"valid": True, "signer_cert_serial": serial, "error": None}
    except Exception as exc:  # noqa: BLE001
        return {"valid": False, "signer_cert_serial": None, "error": str(exc)}


__all__ = ["CertBundle", "load_pkcs12", "sign_invoice_xml", "verify_invoice_xml"]
