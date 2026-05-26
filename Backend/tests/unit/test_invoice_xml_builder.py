"""Smoke tests for invoice XML builder (TT78 Phụ lục 1)."""

from datetime import date

from lxml import etree

from app.application.services.invoice_xml_builder import (
    InvoiceXmlContext,
    build_invoice_xml,
)
from app.domain.entities.bill import Bill, BillDetail
from app.domain.entities.customer import Customer
from app.domain.entities.landlord_profile import LandlordProfile


def _make_bill():
    b = Bill(bill_id=1, contract_id=10, month=4, year=2026, total_amount=3_500_000)
    b.add_detail(BillDetail(None, None, "ROOM", "Tiền phòng tháng 4/2026", 1, 3_000_000, 3_000_000))
    b.add_detail(BillDetail(None, None, "ELECTRIC", "Điện 100 kWh", 100, 3500, 350_000))
    b.add_detail(BillDetail(None, None, "WATER", "Nước 10 m3", 10, 15_000, 150_000))
    b.subtotal_amount = 3_500_000
    return b


def _make_seller():
    return LandlordProfile(
        id=1,
        full_name="Nguyễn Văn A",
        phone="0901234567",
        email="a@example.com",
        cccd="079123456789",
        address="123 Nguyễn Trãi, Q1, TPHCM",
        permanent_address="123 Nguyễn Trãi, Q1, TPHCM",
        tax_code="0123456789",
        invoice_symbol="1C26TQL",
        invoice_form="1",
    )


def _make_buyer():
    return Customer(customer_id=5, full_name="Trần Thị B", phone="0987654321", cccd="123456789012")


def test_build_xml_returns_well_formed():
    ctx = InvoiceXmlContext(
        bill=_make_bill(),
        seller=_make_seller(),
        buyer=_make_buyer(),
        invoice_no="00000001",
        invoice_symbol="1C26TQL",
        invoice_form="1",
        invoice_date=date(2026, 4, 30),
    )
    xml_bytes = build_invoice_xml(ctx)
    root = etree.fromstring(xml_bytes)
    # Strip namespace for assertion
    tag = etree.QName(root.tag).localname
    assert tag == "HDon"


def test_xml_contains_seller_taxcode_and_invoice_no():
    ctx = InvoiceXmlContext(
        bill=_make_bill(),
        seller=_make_seller(),
        buyer=_make_buyer(),
        invoice_no="00000001",
        invoice_symbol="1C26TQL",
        invoice_form="1",
        invoice_date=date(2026, 4, 30),
    )
    xml_bytes = build_invoice_xml(ctx)
    text = xml_bytes.decode("utf-8")
    assert "0123456789" in text  # MST landlord
    assert "00000001" in text     # số hóa đơn
    assert "1C26TQL" in text      # ký hiệu


def test_xml_includes_line_items():
    bill = _make_bill()
    ctx = InvoiceXmlContext(
        bill=bill,
        seller=_make_seller(),
        buyer=_make_buyer(),
        invoice_no="00000001",
        invoice_symbol="1C26TQL",
        invoice_form="1",
        invoice_date=date(2026, 4, 30),
    )
    xml_bytes = build_invoice_xml(ctx)
    root = etree.fromstring(xml_bytes)
    items = root.xpath(".//*[local-name()='HHDVu']")
    assert len(items) == 3  # ROOM + ELECTRIC + WATER (VAT excluded from line items)


def test_xml_handles_no_buyer():
    ctx = InvoiceXmlContext(
        bill=_make_bill(),
        seller=_make_seller(),
        buyer=None,
        invoice_no="00000001",
        invoice_symbol="1C26TQL",
        invoice_form="1",
        invoice_date=date(2026, 4, 30),
    )
    xml_bytes = build_invoice_xml(ctx)
    text = xml_bytes.decode("utf-8")
    assert "Khách lẻ" in text
