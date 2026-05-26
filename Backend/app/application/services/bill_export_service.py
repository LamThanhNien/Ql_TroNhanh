"""Single-bill export service — generate CSV or PDF invoice."""

from __future__ import annotations

import csv
import io
import os
import unicodedata

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.application.unit_of_work import IUnitOfWork
from app.domain.exceptions import NotFoundError
from app.domain.repositories.bill_repository import BillWithContext


_TYPE_LABEL = {
    "ROOM": "Tiền phòng",
    "SERVICE": "Dịch vụ",
    "ELECTRIC": "Điện",
    "WATER": "Nước",
}

_FONT_NAME = "InvoiceFont"
_FONT_REGISTERED: bool | None = None
_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "C:\\Windows\\Fonts\\arial.ttf",
    "C:\\Windows\\Fonts\\DejaVuSans.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
]


def _register_font() -> bool:
    global _FONT_REGISTERED
    if _FONT_REGISTERED is not None:
        return _FONT_REGISTERED
    for path in _FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont(_FONT_NAME, path))
                _FONT_REGISTERED = True
                return True
            except Exception:
                continue
    _FONT_REGISTERED = False
    return False


def _strip_accents(text: str) -> str:
    if not isinstance(text, str):
        return text
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).replace("đ", "d").replace("Đ", "D")


def _fmt_money(v: float) -> str:
    try:
        return f"{v:,.0f} VND"
    except Exception:
        return str(v)


class BillExportService:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def _load(self, bill_id: int):
        bill = await self.uow.bills.get(bill_id)
        if not bill:
            raise NotFoundError("Bill not found")
        contract = await self.uow.contracts.get(bill.contract_id)
        customer = await self.uow.customers.get(contract.customer_id) if contract else None
        room = await self.uow.rooms.get(contract.room_id) if contract else None
        return bill, contract, customer, room

    async def export_csv(self, bill_id: int) -> io.BytesIO:
        bill, contract, customer, room = await self._load(bill_id)

        buf = io.StringIO()
        buf.write("﻿")  # BOM for Excel
        writer = csv.writer(buf)
        writer.writerow(["HÓA ĐƠN TIỀN PHÒNG"])
        writer.writerow([f"Mã hóa đơn", f"#{bill.bill_id}"])
        writer.writerow(["Kỳ", f"{bill.month:02d}/{bill.year}"])
        writer.writerow(["Hợp đồng", f"HĐ #{contract.contract_id}" if contract else ""])
        writer.writerow(["Khách hàng", customer.full_name if customer else ""])
        writer.writerow(["SĐT", customer.phone if customer and customer.phone else ""])
        writer.writerow(["Phòng", room.room_number if room else ""])
        writer.writerow(["Hạn thanh toán", str(bill.due_date) if bill.due_date else ""])
        writer.writerow(["Trạng thái", "Đã thanh toán" if bill.paid == 1 else "Chưa thanh toán"])
        writer.writerow([])
        writer.writerow(["Loại", "Mô tả", "Số lượng", "Đơn giá", "Thành tiền"])
        for d in bill.details or []:
            writer.writerow([
                _TYPE_LABEL.get(d.type, d.type),
                d.description or "",
                d.quantity,
                d.unit_price,
                d.amount,
            ])
        writer.writerow([])
        writer.writerow(["Tổng cộng", "", "", "", bill.total_amount])

        out = io.BytesIO(buf.getvalue().encode("utf-8"))
        out.seek(0)
        return out

    def _build_styles(self):
        has_unicode = _register_font()
        font = _FONT_NAME if has_unicode else "Helvetica"
        font_bold = _FONT_NAME if has_unicode else "Helvetica-Bold"

        def T(s: object) -> str:
            s = "" if s is None else str(s)
            return s if has_unicode else _strip_accents(s)

        styles = getSampleStyleSheet()
        return {
            "T": T, "font": font, "font_bold": font_bold,
            "title": ParagraphStyle("TitleVN", parent=styles["Title"],
                                    fontName=font_bold, fontSize=20, alignment=1, spaceAfter=12),
            "sub": ParagraphStyle("SubVN", parent=styles["Normal"],
                                  fontName=font, fontSize=10, alignment=1, spaceAfter=16),
            "normal": ParagraphStyle("NormalVN", parent=styles["Normal"], fontName=font, fontSize=10),
            "label": ParagraphStyle("LabelVN", parent=styles["Normal"], fontName=font_bold, fontSize=10),
        }

    def _bill_story(self, bill, contract, customer, room, st):
        T, normal, label = st["T"], st["normal"], st["label"]
        story = []
        story.append(Paragraph(T("HÓA ĐƠN TIỀN PHÒNG"), st["title"]))
        story.append(Paragraph(
            T(f"Mã hóa đơn: #{bill.bill_id} — Kỳ {bill.month:02d}/{bill.year}"),
            st["sub"],
        ))
        info_rows = [
            [Paragraph(T("Khách hàng:"), label), Paragraph(T(customer.full_name if customer else "—"), normal)],
            [Paragraph(T("Số điện thoại:"), label), Paragraph(T(customer.phone if customer and customer.phone else "—"), normal)],
            [Paragraph(T("Phòng:"), label), Paragraph(T(room.room_number if room else "—"), normal)],
            [Paragraph(T("Hợp đồng:"), label), Paragraph(T(f"HĐ #{contract.contract_id}" if contract else "—"), normal)],
            [Paragraph(T("Hạn thanh toán:"), label), Paragraph(T(str(bill.due_date) if bill.due_date else "—"), normal)],
            [Paragraph(T("Trạng thái:"), label),
             Paragraph(T("Đã thanh toán" if bill.paid == 1 else "Chưa thanh toán"), normal)],
        ]
        info_tbl = Table(info_rows, colWidths=[45 * mm, 120 * mm])
        info_tbl.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(info_tbl)
        story.append(Spacer(1, 10))

        header = [
            Paragraph(T("Loại"), label), Paragraph(T("Mô tả"), label),
            Paragraph(T("SL"), label), Paragraph(T("Đơn giá"), label),
            Paragraph(T("Thành tiền"), label),
        ]
        data = [header]
        for d in bill.details or []:
            data.append([
                Paragraph(T(_TYPE_LABEL.get(d.type, d.type)), normal),
                Paragraph(T(d.description or ""), normal),
                Paragraph(T(f"{d.quantity:g}"), normal),
                Paragraph(T(_fmt_money(d.unit_price)), normal),
                Paragraph(T(_fmt_money(d.amount)), normal),
            ])
        data.append([
            "", "", "",
            Paragraph(T("Tổng cộng"), label),
            Paragraph(T(_fmt_money(bill.total_amount)), label),
        ])

        tbl = Table(data, colWidths=[25 * mm, 60 * mm, 15 * mm, 35 * mm, 35 * mm])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4472C4")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, -1), st["font"]),
            ("GRID", (0, 0), (-1, -2), 0.4, colors.grey),
            ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
            ("LINEABOVE", (0, -1), (-1, -1), 0.8, colors.black),
            ("BACKGROUND", (-2, -1), (-1, -1), colors.HexColor("#F2F2F2")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 20))
        if bill.paid == 1:
            story.append(Paragraph(T("Cảm ơn quý khách đã thanh toán đúng hạn."), normal))
        else:
            story.append(Paragraph(
                T(f"Vui lòng thanh toán trước ngày {bill.due_date}." if bill.due_date
                  else "Vui lòng thanh toán đúng hạn."),
                normal,
            ))
        return story

    async def export_pdf(self, bill_id: int) -> io.BytesIO:
        bill, contract, customer, room = await self._load(bill_id)
        st = self._build_styles()
        out = io.BytesIO()
        doc = SimpleDocTemplate(
            out, pagesize=A4,
            leftMargin=20 * mm, rightMargin=20 * mm,
            topMargin=18 * mm, bottomMargin=18 * mm,
        )
        doc.build(self._bill_story(bill, contract, customer, room, st))
        out.seek(0)
        return out

    # ─── Bulk export ──────────────────────────────────────────────────────

    def _months_for_scope(self, scope: str, month: int | None, quarter: int | None) -> tuple[int, ...] | None:
        if scope == "year":
            return None
        if scope == "month":
            if month is None:
                raise ValueError("scope='month' requires month")
            return (month,)
        if scope == "quarter":
            if quarter is None:
                raise ValueError("scope='quarter' requires quarter")
            start_m = (quarter - 1) * 3 + 1
            return (start_m, start_m + 1, start_m + 2)
        raise ValueError(f"Invalid scope: {scope}")

    async def _fetch_bulk(self, scope: str, year: int, month: int | None,
                          quarter: int | None) -> list[BillWithContext]:
        months = self._months_for_scope(scope, month, quarter)
        return await self.uow.bills.list_for_bulk_export(year=year, months=months)

    async def export_bulk_csv(self, scope: str, year: int, month: int | None = None,
                              quarter: int | None = None) -> io.BytesIO:
        bills = await self._fetch_bulk(scope, year, month, quarter)

        buf = io.StringIO()
        buf.write("﻿")
        writer = csv.writer(buf)
        writer.writerow([
            "Mã HĐ", "Hợp đồng", "Khách hàng", "Phòng", "Tháng", "Năm",
            "Ngày tạo", "Hạn thanh toán", "Tổng tiền", "Trạng thái",
            "Loại khoản", "Mô tả khoản", "SL", "Đơn giá", "Thành tiền",
        ])

        for bill in bills:
            base = [
                bill.bill_id,
                bill.contract_label or "",
                bill.customer_name or "",
                bill.room_number or "",
                bill.month, bill.year,
                str(bill.created_date) if bill.created_date else "",
                str(bill.due_date) if bill.due_date else "",
                bill.total_amount,
                "Đã thanh toán" if bill.paid == 1 else "Chưa thanh toán",
            ]
            if bill.details:
                for d in bill.details:
                    writer.writerow(base + [
                        _TYPE_LABEL.get(d.type, d.type),
                        d.description or "",
                        d.quantity, d.unit_price, d.amount,
                    ])
            else:
                writer.writerow(base + ["", "", "", "", ""])

        out = io.BytesIO(buf.getvalue().encode("utf-8"))
        out.seek(0)
        return out

    async def export_bulk_pdf(self, scope: str, year: int, month: int | None = None,
                              quarter: int | None = None) -> io.BytesIO:
        # Option A: use _fetch_bulk for filtering, then load full entities per bill
        # for _bill_story which relies on domain entity attributes.  The N+1 remains
        # only for the PDF path; CSV is fully denormalized.
        bills_ctx = await self._fetch_bulk(scope, year, month, quarter)
        st = self._build_styles()

        out = io.BytesIO()
        doc = SimpleDocTemplate(
            out, pagesize=A4,
            leftMargin=20 * mm, rightMargin=20 * mm,
            topMargin=18 * mm, bottomMargin=18 * mm,
        )

        story = []
        if not bills_ctx:
            story.append(Paragraph(st["T"]("Không có hóa đơn nào trong phạm vi đã chọn."), st["normal"]))
        else:
            for i, ctx in enumerate(bills_ctx):
                bill = await self.uow.bills.get(ctx.bill_id)
                contract = await self.uow.contracts.get(ctx.contract_id) if ctx.contract_id else None
                customer = await self.uow.customers.get(contract.customer_id) if contract else None
                room = await self.uow.rooms.get(contract.room_id) if contract else None
                if i > 0:
                    story.append(PageBreak())
                story.extend(self._bill_story(bill, contract, customer, room, st))
        doc.build(story)
        out.seek(0)
        return out
