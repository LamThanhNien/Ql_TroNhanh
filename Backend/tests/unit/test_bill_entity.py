"""Unit tests for Bill domain entity."""

import pytest
from datetime import date

from app.domain.entities.bill import Bill, BillDetail


class TestBillDetail:
    def test_calculate_amount(self):
        d = BillDetail(detail_id=None, bill_id=1, type="ELECTRIC", description="Electricity",
                       quantity=150, unit_price=3500)
        result = d.calculate_amount()
        assert result == 525_000
        assert d.amount == 525_000


class TestBill:
    def _make_bill(self):
        return Bill(
            bill_id=1,
            contract_id=1,
            month=3,
            year=2024,
            total_amount=0,
            due_date=date(2024, 4, 5),
        )

    def test_add_details_and_calculate(self):
        b = self._make_bill()
        b.add_detail(BillDetail(None, None, "ROOM", "Room rent", 1, 3_000_000, 3_000_000))
        b.add_detail(BillDetail(None, None, "ELECTRIC", "Electric", 150, 3500, 525_000))
        b.add_detail(BillDetail(None, None, "WATER", "Water", 10, 15000, 150_000))
        total = b.calculate_total()
        assert total == 3_675_000
        assert b.total_amount == 3_675_000

    def test_vat_passthrough_split(self):
        b = self._make_bill()
        b.add_detail(BillDetail(None, None, "ROOM", "Room rent", 1, 3_000_000, 3_000_000))
        b.add_detail(BillDetail(None, None, "ELECTRIC", "Electric", 100, 3500, 350_000))
        # Add VAT pass-through detail (5% × 3,350,000 = 167,500)
        b.add_detail(BillDetail(None, None, BillDetail.TYPE_VAT, "VAT 5%", 1, 167_500, 167_500))
        total = b.calculate_total()
        assert total == 3_517_500
        assert b.vat_amount == 167_500
        assert b.subtotal_amount == 3_350_000

    def test_is_overdue(self):
        b = self._make_bill()
        assert b.is_overdue(as_of=date(2024, 5, 1))
        assert not b.is_overdue(as_of=date(2024, 3, 1))

    def test_paid_not_overdue(self):
        b = self._make_bill()
        b.mark_paid()
        assert not b.is_overdue(as_of=date(2024, 5, 1))

    def test_check_fully_paid(self):
        b = self._make_bill()
        b.total_amount = 3_000_000
        b.check_fully_paid(3_000_000)
        assert b.is_paid()

    def test_check_partially_paid(self):
        b = self._make_bill()
        b.total_amount = 3_000_000
        b.check_fully_paid(1_000_000)
        assert not b.is_paid()

    def test_check_overpaid(self):
        b = self._make_bill()
        b.total_amount = 3_000_000
        b.check_fully_paid(5_000_000)
        assert b.is_paid()


class TestBillSigningLifecycle:
    def _make_bill(self):
        b = Bill(bill_id=42, contract_id=1, month=3, year=2026, total_amount=3_000_000)
        b.add_detail(BillDetail(None, None, "ROOM", "Tiền phòng", 1, 3_000_000, 3_000_000))
        return b

    def test_compute_content_hash_deterministic(self):
        a = self._make_bill()
        b = self._make_bill()
        assert a.compute_content_hash() == b.compute_content_hash()

    def test_freeze_for_signing_marks_signed(self):
        b = self._make_bill()
        b.freeze_for_signing(
            invoice_no="00000001",
            invoice_symbol="1C26TQL",
            signer_id=99,
            signer_cert_serial="abcdef0123",
            signed_xml="<HDon/>",
        )
        assert b.is_signed()
        assert b.invoice_no == "00000001"
        assert b.signer_cert_serial == "abcdef0123"
        assert b.xml_hash == b.compute_content_hash()

    def test_freeze_twice_raises(self):
        b = self._make_bill()
        b.freeze_for_signing(
            invoice_no="00000001",
            invoice_symbol="1C26TQL",
            signer_id=1,
            signer_cert_serial="x",
            signed_xml="<HDon/>",
        )
        with pytest.raises(Exception):
            b.freeze_for_signing(
                invoice_no="00000002",
                invoice_symbol="1C26TQL",
                signer_id=1,
                signer_cert_serial="y",
                signed_xml="<HDon/>",
            )

    def test_assert_mutable_blocks_signed(self):
        b = self._make_bill()
        b.freeze_for_signing(
            invoice_no="00000001",
            invoice_symbol="1C26TQL",
            signer_id=1,
            signer_cert_serial="x",
            signed_xml="<HDon/>",
        )
        with pytest.raises(Exception):
            b.assert_mutable()

    def test_cancel_signature_only_after_sign(self):
        b = self._make_bill()
        with pytest.raises(Exception):
            b.cancel_signature()
        b.freeze_for_signing(
            invoice_no="00000001",
            invoice_symbol="1C26TQL",
            signer_id=1,
            signer_cert_serial="x",
            signed_xml="<HDon/>",
        )
        b.cancel_signature()
        assert b.is_signature_cancelled()


def test_import_outstanding_blocks_signing():
    import pytest
    from app.domain.exceptions import DomainError
    b = Bill.import_outstanding(
        contract_id=1, month=4, year=2026,
        total_amount=3_500_000,
        description="Công nợ chuyển sang từ chủ trọ cũ",
    )
    assert b.paid == Bill.UNPAID
    assert b.import_origin == "OUTSTANDING_LEGACY"
    assert b.signature_status == Bill.SIGNATURE_UNSIGNED
    assert b.total_amount == 3_500_000
    assert len(b.details) == 1
    assert b.details[0].description == "Công nợ chuyển sang từ chủ trọ cũ"

    with pytest.raises(DomainError, match="legacy"):
        b.freeze_for_signing(
            invoice_no="0001", invoice_symbol="1C26TXX",
            signer_id=1, signer_cert_serial="x", signed_xml="<x/>",
        )
