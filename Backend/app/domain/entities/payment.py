"""Payment domain entity."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.exceptions import DomainError


@dataclass
class Payment:
    payment_id: int | None
    bill_id: int | None
    amount_paid: float
    landlord_account_id: int | None = None
    payment_method: str | None = None  # Tiền mặt, Chuyển khoản, QR Code
    status: int = 0  # 0=Pending, 1=Success
    transaction_ref: str | None = None
    note: str | None = None
    customer_id: int | None = None
    payment_origin: str | None = None
    # SePay webhook idempotency key — `id` field from webhook payload.
    # Unique constraint at DB layer prevents duplicate Payment rows from retried
    # webhooks. Null for non-SePay (cash, manual, deposit legacy) payments.
    sepay_tx_id: int | None = None
    created_date: datetime | None = None
    updated_date: datetime | None = None
    events: list = field(default_factory=list, repr=False)

    STATUS_PENDING = 0
    STATUS_SUCCESS = 1

    PAYMENT_ORIGIN_DEPOSIT_LEGACY = "DEPOSIT_LEGACY"
    PAYMENT_ORIGIN_OUTSTANDING_LEGACY = "OUTSTANDING_LEGACY"
    PAYMENT_ORIGIN_NORMAL = "NORMAL"

    @classmethod
    def import_deposit_legacy(
        cls,
        *,
        customer_id: int,
        amount: float,
        paid_at: datetime,
        note: str | None = None,
    ) -> "Payment":
        return cls(
            payment_id=None,
            bill_id=None,
            customer_id=customer_id,
            amount_paid=amount,
            payment_method="Tiền mặt",
            status=cls.STATUS_SUCCESS,
            payment_origin=cls.PAYMENT_ORIGIN_DEPOSIT_LEGACY,
            note=note or "Cọc đã thu trước khi onboarding",
            created_date=paid_at,
        )

    def confirm(self):
        if self.status == self.STATUS_SUCCESS:
            raise DomainError("Payment already confirmed")
        self.status = self.STATUS_SUCCESS

    def cancel(self):
        if self.status == self.STATUS_SUCCESS:
            raise DomainError("Cannot cancel a confirmed payment")
        self.status = self.STATUS_PENDING
