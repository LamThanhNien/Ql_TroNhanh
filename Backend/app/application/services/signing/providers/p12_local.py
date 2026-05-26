"""P12-local signing provider — wraps the existing signxml flow.

Reads a PKCS#12 file from disk, decrypts password from the LandlordCertificate
record, and signs XML with XAdES-BES enveloped. Sync — returns STATUS_SIGNED
immediately.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from app.application.services.cert_password_crypto import decrypt_password
from app.application.services.invoice_signer import load_pkcs12, sign_invoice_xml
from app.application.services.signing.provider import (
    PROVIDER_P12_LOCAL,
    ISignatureProvider,
    SignTransaction,
    SigningContext,
)


@dataclass
class P12LocalConfig:
    cert_path: str
    cert_password_encrypted: str


class P12LocalProvider:
    name = PROVIDER_P12_LOCAL

    def __init__(self, config: P12LocalConfig):
        self.config = config

    async def sign(self, ctx: SigningContext) -> SignTransaction:
        try:
            pw = decrypt_password(self.config.cert_password_encrypted)
            with open(self.config.cert_path, "rb") as fh:
                p12_bytes = fh.read()
            bundle = load_pkcs12(p12_bytes, pw)
        except FileNotFoundError as exc:
            return SignTransaction(
                transaction_id="",
                status=SignTransaction.STATUS_ERROR,
                provider=self.name,
                error=f"Cert file not found: {exc}",
            )
        except Exception as exc:  # noqa: BLE001
            return SignTransaction(
                transaction_id="",
                status=SignTransaction.STATUS_ERROR,
                provider=self.name,
                error=f"Cert load failed: {exc}",
            )

        try:
            signed_xml = sign_invoice_xml(ctx.document_xml, bundle)
        except Exception as exc:  # noqa: BLE001
            return SignTransaction(
                transaction_id="",
                status=SignTransaction.STATUS_ERROR,
                provider=self.name,
                error=f"Sign failed: {exc}",
            )

        cert_pem_lines = [
            "-----BEGIN CERTIFICATE-----\n",
            bundle.certificate.public_bytes(
                __import__("cryptography").hazmat.primitives.serialization.Encoding.PEM
            ).decode(),
            "-----END CERTIFICATE-----\n",
        ]
        return SignTransaction(
            transaction_id=hashlib.sha1(signed_xml).hexdigest()[:16],
            status=SignTransaction.STATUS_SIGNED,
            provider=self.name,
            signed_xml=signed_xml,
            signer_cert_pem="".join(cert_pem_lines).encode(),
            signer_cert_serial=bundle.serial,
        )

    async def check_status(self, transaction_id: str) -> SignTransaction:
        # Sync provider — there's nothing to poll. Caller persists the
        # signed bytes immediately after sign().
        return SignTransaction(
            transaction_id=transaction_id,
            status=SignTransaction.STATUS_SIGNED,
            provider=self.name,
        )
