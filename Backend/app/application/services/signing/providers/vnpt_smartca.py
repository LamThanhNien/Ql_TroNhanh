"""VNPT SmartCA Remote Signing provider — SKELETON.

This is a non-functional placeholder. To activate, you need:
1. Sign a partner agreement with VNPT — obtain client_id and client_secret.
2. Install httpx if not already present (already in requirements via FastAPI).
3. Implement the OAuth2 token cache + sign_request + status polling exactly
   per https://doitac-smartca.vnpt.vn/help/docs/tich-hop-ky-so-webapi/ .

Architecture notes for the future implementer:
- ``sign(ctx)`` should:
    a. Obtain access_token (cache 1h)
    b. POST /signatures/sign  with hash of document
    c. Return STATUS_PENDING + transaction_id from CA
- ``check_status(tx_id)`` polls /signatures/{tx_id} until STATUS_SIGNED
  (signature_value returned in base64) or STATUS_EXPIRED/REJECTED.
- After STATUS_SIGNED, caller wraps the raw signature_value into a
  XAdES envelope (the document_xml minus the empty SignatureValue node)
  — VNPT only signs the hash, the assembly is your responsibility.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.signing.provider import (
    PROVIDER_VNPT_SMARTCA,
    SignTransaction,
    SigningContext,
)


@dataclass
class VNPTSmartCAConfig:
    username: str  # = MST landlord (chứng thư resolver)
    client_id: str
    client_secret: str
    environment: str = "prod"  # "prod" | "sandbox"


class VNPTSmartCAProvider:
    name = PROVIDER_VNPT_SMARTCA

    BASE_URLS = {
        "prod": "https://gwsca.vnpt.vn/sca/sp769",
        "sandbox": "https://rmgateway.vnptit.vn/sca/sp769",
    }

    def __init__(self, config: VNPTSmartCAConfig):
        self.config = config
        self.base_url = self.BASE_URLS[config.environment]

    async def sign(self, ctx: SigningContext) -> SignTransaction:
        raise NotImplementedError(
            "VNPT SmartCA integration not implemented. "
            "See class docstring for activation steps."
        )

    async def check_status(self, transaction_id: str) -> SignTransaction:
        raise NotImplementedError(
            "VNPT SmartCA integration not implemented."
        )
