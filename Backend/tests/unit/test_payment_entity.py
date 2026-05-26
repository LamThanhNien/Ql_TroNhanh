from datetime import datetime
from app.domain.entities.payment import Payment


def test_import_deposit_legacy_no_bill_required():
    p = Payment.import_deposit_legacy(
        customer_id=42,
        amount=5_000_000,
        paid_at=datetime(2025, 1, 15),
        note="Cọc đã thu khi ký hợp đồng giấy",
    )
    assert p.bill_id is None
    assert p.customer_id == 42
    assert p.payment_origin == "DEPOSIT_LEGACY"
    assert p.amount_paid == 5_000_000
    assert p.status == Payment.STATUS_SUCCESS
    assert p.payment_method == "Tiền mặt"
