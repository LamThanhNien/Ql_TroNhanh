"""Bill and BillDetail domain entities."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date, datetime

from app.domain.exceptions import DomainError


@dataclass
class BillDetail:
    detail_id: int | None
    bill_id: int | None
    type: str  # ROOM, SERVICE, ELECTRIC, WATER
    description: str | None
    quantity: float = 1.0
    unit_price: float = 0.0
    amount: float = 0.0

    TYPE_ROOM = "ROOM"
    TYPE_SERVICE = "SERVICE"
    TYPE_ELECTRIC = "ELECTRIC"
    TYPE_WATER = "WATER"
    TYPE_VAT = "VAT"

    def calculate_amount(self) -> float:
        self.amount = self.quantity * self.unit_price
        return self.amount


@dataclass
class Bill:
    bill_id: int | None
    contract_id: int
    month: int
    year: int
    landlord_account_id: int | None = None
    total_amount: float = 0.0
    subtotal_amount: float = 0.0  # tổng gốc chưa thuế
    vat_amount: float = 0.0       # chỉ có giá trị khi tax_mode=TENANT_PASSTHROUGH
    due_date: date | None = None
    paid: int = 0  # 0=Unpaid, 1=Paid
    # ── e-invoice signing fields (TT78/2021 + ND123/2020) ──────────────────
    signature_status: int = 0       # 0=Unsigned, 1=Signed, 2=Cancelled
    invoice_no: str | None = None   # số hóa đơn (sequential, sinh tại sign)
    invoice_symbol: str | None = None  # ký hiệu hóa đơn (e.g., "1C25TXX")
    xml_content: str | None = None  # signed XML (nullable until signed)
    xml_hash: str | None = None     # SHA256 hex (64) of canonical XML, frozen at sign
    signed_at: datetime | None = None
    signer_id: int | None = None
    signer_cert_serial: str | None = None
    version: int = 1
    import_origin: str | None = None
    created_date: datetime | None = None
    updated_date: datetime | None = None
    details: list[BillDetail] = field(default_factory=list)
    events: list = field(default_factory=list, repr=False)

    UNPAID = 0
    PAID = 1

    SIGNATURE_UNSIGNED = 0
    SIGNATURE_SIGNED = 1
    SIGNATURE_CANCELLED = 2

    IMPORT_ORIGIN_OUTSTANDING = "OUTSTANDING_LEGACY"

    def is_paid(self) -> bool:
        return self.paid == self.PAID

    def is_signed(self) -> bool:
        return self.signature_status == self.SIGNATURE_SIGNED

    def is_signature_cancelled(self) -> bool:
        return self.signature_status == self.SIGNATURE_CANCELLED

    def is_overdue(self, as_of: date | None = None) -> bool:
        if self.is_paid() or self.due_date is None:
            return False
        ref = as_of or date.today()
        return self.due_date < ref

    def mark_paid(self):
        self.paid = self.PAID

    def mark_unpaid(self):
        self.paid = self.UNPAID

    def calculate_total(self) -> float:
        """Sum all detail amounts into total. Also compute subtotal/vat split."""
        self.total_amount = sum(d.amount for d in self.details)
        self.vat_amount = sum(d.amount for d in self.details if d.type == BillDetail.TYPE_VAT)
        self.subtotal_amount = self.total_amount - self.vat_amount
        return self.total_amount

    def add_detail(self, detail: BillDetail):
        detail.bill_id = self.bill_id
        self.details.append(detail)

    def check_fully_paid(self, total_paid: float):
        if total_paid >= self.total_amount:
            self.mark_paid()
        else:
            self.mark_unpaid()

    # ── Signing lifecycle ──────────────────────────────────────────────────
    def compute_content_hash(self) -> str:
        """SHA256 of normalized JSON of legally-binding fields (independent of XML).

        Mirrors `Contract.compute_content_hash` pattern. Recomputing this later and
        comparing to ``xml_hash`` is the tamper check independent of CA signature.
        """
        payload = {
            "bill_id": self.bill_id,
            "contract_id": self.contract_id,
            "month": self.month,
            "year": self.year,
            "total_amount": self.total_amount,
            "subtotal_amount": self.subtotal_amount,
            "vat_amount": self.vat_amount,
            "invoice_no": self.invoice_no,
            "invoice_symbol": self.invoice_symbol,
            "version": self.version,
            "details": [
                {
                    "type": d.type,
                    "description": d.description or "",
                    "quantity": d.quantity,
                    "unit_price": d.unit_price,
                    "amount": d.amount,
                }
                for d in (self.details or [])
            ],
        }
        canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(canon.encode("utf-8")).hexdigest()

    def freeze_for_signing(
        self,
        *,
        invoice_no: str,
        invoice_symbol: str,
        signer_id: int,
        signer_cert_serial: str,
        signed_xml: str,
    ) -> None:
        """Transition Unsigned → Signed. Store XML + metadata + content hash.

        Once frozen, the bill is immutable except for ``paid`` flag.
        """
        if self.import_origin == self.IMPORT_ORIGIN_OUTSTANDING:
            raise DomainError("Bill legacy/outstanding không được ký số (không lùi ngày)")
        if self.signature_status != self.SIGNATURE_UNSIGNED:
            raise DomainError("Hóa đơn đã ký hoặc đã hủy chữ ký, không thể ký lại")
        self.invoice_no = invoice_no
        self.invoice_symbol = invoice_symbol
        self.signature_status = self.SIGNATURE_SIGNED
        self.signer_id = signer_id
        self.signer_cert_serial = signer_cert_serial
        self.signed_at = datetime.utcnow()
        self.xml_content = signed_xml
        self.xml_hash = self.compute_content_hash()

    def cancel_signature(self) -> None:
        if self.signature_status != self.SIGNATURE_SIGNED:
            raise DomainError("Chỉ hóa đơn đã ký mới có thể hủy chữ ký")
        self.signature_status = self.SIGNATURE_CANCELLED

    def assert_mutable(self) -> None:
        """Raise if bill is signed (and not cancelled). Caller uses before any edit."""
        if self.signature_status == self.SIGNATURE_SIGNED:
            raise DomainError(
                "Hóa đơn đã ký số, không thể sửa nội dung. "
                "Vui lòng hủy chữ ký rồi tạo hóa đơn thay thế."
            )

    @classmethod
    def import_outstanding(
        cls,
        *,
        contract_id: int,
        month: int,
        year: int,
        total_amount: float,
        description: str = "Công nợ chuyển sang",
    ) -> "Bill":
        b = cls(
            bill_id=None,
            contract_id=contract_id,
            month=month,
            year=year,
            total_amount=total_amount,
            subtotal_amount=total_amount,
            vat_amount=0.0,
            paid=cls.UNPAID,
            signature_status=cls.SIGNATURE_UNSIGNED,
            import_origin=cls.IMPORT_ORIGIN_OUTSTANDING,
        )
        b.add_detail(BillDetail(
            detail_id=None, bill_id=None,
            type=BillDetail.TYPE_ROOM,
            description=description,
            quantity=1, unit_price=total_amount, amount=total_amount,
        ))
        return b
