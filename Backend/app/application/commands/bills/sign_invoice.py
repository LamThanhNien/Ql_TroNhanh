"""Sign invoice command — uses ISignatureProvider abstraction.

Flow:
    Build XML → Hash → provider.sign() → freeze bill → audit

Provider abstraction means switching from P12-local to VNPT SmartCA is a
config change (LandlordCertificate.provider_type), not a code change here.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date

from app.application.services.audit_logger import AuditLogger
from app.application.services.invoice_xml_builder import InvoiceXmlContext, build_invoice_xml
from app.application.services.signing.provider import SignTransaction, SigningContext
from app.application.services.signing.provider_factory import build_provider
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.bill import Bill
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class SignInvoiceCommand:
    bill_id: int
    signer_id: int
    actor_username: str | None = None
    actor_ip: str | None = None


class SignInvoiceHandler:
    DEFAULT_INVOICE_SYMBOL = "1C26TQL"
    DEFAULT_INVOICE_FORM = "1"

    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: SignInvoiceCommand) -> Bill:
        bill = await self.uow.bills.get(cmd.bill_id)
        if not bill:
            raise NotFoundError("Bill", cmd.bill_id)
        if bill.is_signed():
            raise DomainError("Hóa đơn đã được ký số")
        if bill.is_signature_cancelled():
            raise DomainError("Hóa đơn đã bị hủy chữ ký, không thể ký lại")

        seller = await self.uow.landlord_profile.get_singleton()
        if not seller:
            raise DomainError("Chưa có hồ sơ chủ trọ. Vui lòng cập nhật trước khi ký hóa đơn.")
        if not (seller.tax_code or "").strip():
            raise DomainError(
                "Hồ sơ chủ trọ thiếu Mã số thuế (MST). "
                "Vui lòng cập nhật MST trước khi ký hóa đơn."
            )

        cert = await self.uow.landlord_certificates.get_for_account(cmd.signer_id)
        if not cert:
            raise DomainError(
                "Chưa có chứng thư số CA. "
                "Vui lòng tải lên file P12 ở trang Cấu hình chứng thư số."
            )
        if cert.is_expired():
            raise DomainError("Chứng thư số đã hết hạn. Vui lòng cập nhật.")

        contract = await self.uow.contracts.get(bill.contract_id)
        if not contract:
            raise NotFoundError("Contract", bill.contract_id)
        buyer = await self.uow.customers.get(contract.customer_id)

        invoice_symbol = (seller.invoice_symbol or self.DEFAULT_INVOICE_SYMBOL).strip()
        invoice_form = (seller.invoice_form or self.DEFAULT_INVOICE_FORM).strip()
        invoice_no = await self.uow.bills.next_invoice_no(invoice_symbol, bill.year)

        ctx_xml = InvoiceXmlContext(
            bill=bill,
            seller=seller,
            buyer=buyer,
            invoice_no=invoice_no,
            invoice_symbol=invoice_symbol,
            invoice_form=invoice_form,
            invoice_date=date.today(),
        )
        unsigned_xml = build_invoice_xml(ctx_xml)
        document_hash = hashlib.sha256(unsigned_xml).digest()

        provider = build_provider(cert)
        signing_ctx = SigningContext(
            landlord_account_id=cert.landlord_account_id,
            bill_id=bill.bill_id,
            document_xml=unsigned_xml,
            document_hash=document_hash,
            document_filename=f"bill_{bill.bill_id}.xml",
        )
        tx = await provider.sign(signing_ctx)

        if tx.status == SignTransaction.STATUS_ERROR:
            raise DomainError(f"Lỗi khi ký số: {tx.error}")
        if tx.status == SignTransaction.STATUS_PENDING:
            # Async provider (e.g., VNPT SmartCA) — caller must poll
            # /bills/{id}/sign-status. Persist transaction reference so
            # the polling endpoint knows what to check.
            raise DomainError(
                "Yêu cầu chữ ký đang chờ xác nhận trên app SmartCA. "
                f"Transaction: {tx.transaction_id}. "
                "Vui lòng mở app, xác nhận, rồi thử lại."
            )
        if tx.status != SignTransaction.STATUS_SIGNED:
            raise DomainError(f"Ký số thất bại: status={tx.status}, error={tx.error}")

        if tx.signed_xml is None or tx.signer_cert_serial is None:
            raise DomainError("Provider không trả về dữ liệu ký hợp lệ")

        bill.freeze_for_signing(
            invoice_no=invoice_no,
            invoice_symbol=invoice_symbol,
            signer_id=cmd.signer_id,
            signer_cert_serial=tx.signer_cert_serial,
            signed_xml=tx.signed_xml.decode("utf-8"),
        )
        saved = await self.uow.bills.update(bill)

        await AuditLogger(self.uow).log(
            action="SIGN_INVOICE",
            actor_id=cmd.signer_id,
            actor_username=cmd.actor_username,
            actor_ip=cmd.actor_ip,
            target_type="bill",
            target_id=saved.bill_id,
            description=(
                f"Ký số hóa đơn #{saved.bill_id} — "
                f"{invoice_symbol}/{invoice_no}, "
                f"provider={tx.provider}, cert serial={tx.signer_cert_serial}"
            ),
        )
        await self.uow.commit()
        return saved
