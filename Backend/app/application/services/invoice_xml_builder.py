"""TT78/2021 Phụ lục 1 XML builder.

Generates the ``<HDon>`` payload that becomes the legally-valid e-invoice once
the landlord's CA signature is wrapped around it. Schema follows the *hóa đơn
không mã của cơ quan thuế* template (TT78 mode 2): the seller signs without a
GDT-issued code.

Out of scope here: transmission to GDT (`MCCQT` block omitted). The XML is
identical to what would be sent — adding the GDT round-trip later only requires
a transport layer, not a schema change.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from lxml import etree

from app.domain.entities.bill import Bill, BillDetail
from app.domain.entities.customer import Customer
from app.domain.entities.landlord_profile import LandlordProfile


@dataclass
class InvoiceXmlContext:
    bill: Bill
    seller: LandlordProfile
    buyer: Customer | None
    invoice_no: str
    invoice_symbol: str
    invoice_form: str
    invoice_date: date


def build_invoice_xml(ctx: InvoiceXmlContext) -> bytes:
    """Return canonical (pretty=False) UTF-8 XML bytes."""
    nsmap = {None: "http://kekhaithue.gdt.gov.vn/TKhaiThue"}
    root = etree.Element("HDon", nsmap=nsmap)
    dl = etree.SubElement(root, "DLHDon")

    # ── TTChung (general info) ─────────────────────────────────────────────
    tt = etree.SubElement(dl, "TTChung")
    _add(tt, "PBan", "4.0")
    _add(tt, "THDon", "1")  # 1 = GTGT
    _add(tt, "KHMSHDon", ctx.invoice_form or "1")
    _add(tt, "KHHDon", ctx.invoice_symbol)
    _add(tt, "SHDon", ctx.invoice_no)
    _add(tt, "NLap", ctx.invoice_date.isoformat())
    _add(tt, "DVTTe", "VND")
    _add(tt, "TGia", "1")
    _add(tt, "HTTToan", "TM/CK")  # tiền mặt / chuyển khoản

    # ── NDHDon (invoice content) ───────────────────────────────────────────
    nd = etree.SubElement(dl, "NDHDon")

    nban = etree.SubElement(nd, "NBan")
    _add(nban, "Ten", ctx.seller.full_name or "")
    _add(nban, "MST", ctx.seller.tax_code or "")
    _add(nban, "DChi", ctx.seller.address or ctx.seller.permanent_address or "")
    if ctx.seller.phone:
        _add(nban, "SDThoai", ctx.seller.phone)
    if ctx.seller.email:
        _add(nban, "DCTDTu", ctx.seller.email)

    nmua = etree.SubElement(nd, "NMua")
    if ctx.buyer:
        _add(nmua, "Ten", ctx.buyer.full_name or "")
        if ctx.buyer.cccd:
            _add(nmua, "MST", "")  # tenants thường không có MST cá nhân
            _add(nmua, "CCCD", ctx.buyer.cccd)
        else:
            _add(nmua, "MST", "")
        _add(nmua, "DChi", ctx.buyer.address or ctx.buyer.permanent_address or "")
        if ctx.buyer.phone:
            _add(nmua, "SDThoai", ctx.buyer.phone)
    else:
        _add(nmua, "Ten", "Khách lẻ")
        _add(nmua, "MST", "")

    ds = etree.SubElement(nd, "DSHHDVu")
    line_no = 0
    for d in (ctx.bill.details or []):
        if d.type == BillDetail.TYPE_VAT:
            continue  # VAT lines roll up into TToan
        line_no += 1
        hh = etree.SubElement(ds, "HHDVu")
        _add(hh, "TChat", "1")  # 1 = hàng hóa/dịch vụ thường
        _add(hh, "STT", str(line_no))
        _add(hh, "THHDVu", d.description or _default_label(d.type))
        _add(hh, "DVTinh", _default_unit(d.type))
        _add(hh, "SLuong", _fmt_qty(d.quantity))
        _add(hh, "DGia", _fmt_amt(d.unit_price))
        _add(hh, "ThTien", _fmt_amt(d.amount))
        _add(hh, "TSuat", "KCT")  # không chịu thuế for residential rent (default)

    tt_pay = etree.SubElement(nd, "TToan")
    breakdown = etree.SubElement(tt_pay, "THTTLTSuat")
    rate = etree.SubElement(breakdown, "LTSuat")
    _add(rate, "TSuat", "KCT" if (ctx.bill.vat_amount or 0) <= 0 else "10%")
    _add(rate, "ThTien", _fmt_amt(ctx.bill.subtotal_amount or ctx.bill.total_amount))
    _add(rate, "TThue", _fmt_amt(ctx.bill.vat_amount or 0))
    _add(tt_pay, "TgTCThue", _fmt_amt(ctx.bill.subtotal_amount or ctx.bill.total_amount))
    _add(tt_pay, "TgTThue", _fmt_amt(ctx.bill.vat_amount or 0))
    _add(tt_pay, "TgTTTBSo", _fmt_amt(ctx.bill.total_amount))
    _add(tt_pay, "TgTTTBChu", _amount_to_words_vnd(ctx.bill.total_amount))

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _add(parent, tag: str, value: str) -> None:
    el = etree.SubElement(parent, tag)
    el.text = value if value is not None else ""


def _fmt_amt(v: float | int | None) -> str:
    if v is None:
        return "0"
    return f"{float(v):.2f}"


def _fmt_qty(v: float | int | None) -> str:
    if v is None:
        return "1"
    f = float(v)
    return f"{f:.4f}".rstrip("0").rstrip(".") or "1"


def _default_label(type_: str) -> str:
    return {
        BillDetail.TYPE_ROOM: "Tiền thuê phòng",
        BillDetail.TYPE_ELECTRIC: "Tiền điện",
        BillDetail.TYPE_WATER: "Tiền nước",
        BillDetail.TYPE_SERVICE: "Dịch vụ",
    }.get(type_, "Khoản thu khác")


def _default_unit(type_: str) -> str:
    return {
        BillDetail.TYPE_ROOM: "Tháng",
        BillDetail.TYPE_ELECTRIC: "kWh",
        BillDetail.TYPE_WATER: "m3",
    }.get(type_, "Lần")


_ONES = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _amount_to_words_vnd(amount: float) -> str:
    """Best-effort Vietnamese money-to-words. Sufficient for invoice display."""
    n = int(round(amount))
    if n <= 0:
        return "Không đồng"
    parts: list[str] = []

    def _three(num: int) -> str:
        h, rem = divmod(num, 100)
        t, u = divmod(rem, 10)
        s = []
        if h:
            s.append(f"{_ONES[h]} trăm")
        elif t or u:
            s.append("không trăm")
        if t > 1:
            s.append(f"{_ONES[t]} mươi")
            if u == 1:
                s.append("mốt")
            elif u == 5:
                s.append("lăm")
            elif u:
                s.append(_ONES[u])
        elif t == 1:
            s.append("mười")
            if u == 5:
                s.append("lăm")
            elif u:
                s.append(_ONES[u])
        elif u:
            s.append(f"lẻ {_ONES[u]}")
        return " ".join(s).strip()

    units = ["", "nghìn", "triệu", "tỷ"]
    chunks: list[int] = []
    while n > 0:
        chunks.append(n % 1000)
        n //= 1000
    for i in range(len(chunks) - 1, -1, -1):
        if chunks[i] or i == 0:
            seg = _three(chunks[i]) if (i < len(chunks) - 1 or chunks[i] >= 100) else _three_short(chunks[i])
            parts.append(f"{seg} {units[i]}".strip())
    s = " ".join(parts).strip()
    return (s[:1].upper() + s[1:]) + " đồng chẵn"


def _three_short(num: int) -> str:
    h, rem = divmod(num, 100)
    t, u = divmod(rem, 10)
    out = []
    if h:
        out.append(f"{_ONES[h]} trăm")
    if t > 1:
        out.append(f"{_ONES[t]} mươi")
        if u == 1:
            out.append("mốt")
        elif u == 5:
            out.append("lăm")
        elif u:
            out.append(_ONES[u])
    elif t == 1:
        out.append("mười")
        if u == 5:
            out.append("lăm")
        elif u:
            out.append(_ONES[u])
    elif u:
        if h:
            out.append(f"lẻ {_ONES[u]}")
        else:
            out.append(_ONES[u])
    return " ".join(out).strip()
