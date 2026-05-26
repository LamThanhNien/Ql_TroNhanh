"""Verify invoice XML signature — independent tamper + cert check."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.invoice_signer import verify_invoice_xml
from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError


@dataclass
class VerifyInvoiceSignatureQuery:
    bill_id: int


@dataclass
class VerifyInvoiceSignatureResult:
    bill_id: int
    has_xml: bool
    signature_valid: bool
    stored_hash: str | None
    computed_hash: str
    hash_match: bool
    signer_cert_serial: str | None
    signed_at: str | None
    error: str | None


class VerifyInvoiceSignatureHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, q: VerifyInvoiceSignatureQuery) -> VerifyInvoiceSignatureResult:
        bill = await self.uow.bills.get(q.bill_id)
        if not bill:
            raise NotFoundError("Bill", q.bill_id)

        computed = bill.compute_content_hash()
        if not bill.xml_content:
            return VerifyInvoiceSignatureResult(
                bill_id=bill.bill_id,
                has_xml=False,
                signature_valid=False,
                stored_hash=bill.xml_hash,
                computed_hash=computed,
                hash_match=False,
                signer_cert_serial=bill.signer_cert_serial,
                signed_at=str(bill.signed_at) if bill.signed_at else None,
                error="Hóa đơn chưa được ký số",
            )

        sig_result = verify_invoice_xml(bill.xml_content.encode("utf-8"))
        return VerifyInvoiceSignatureResult(
            bill_id=bill.bill_id,
            has_xml=True,
            signature_valid=bool(sig_result.get("valid")),
            stored_hash=bill.xml_hash,
            computed_hash=computed,
            hash_match=(bill.xml_hash == computed) if bill.xml_hash else False,
            signer_cert_serial=sig_result.get("signer_cert_serial") or bill.signer_cert_serial,
            signed_at=str(bill.signed_at) if bill.signed_at else None,
            error=sig_result.get("error"),
        )
