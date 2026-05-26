"""CT01 PDF export — Tờ khai thay đổi thông tin cư trú.

Mẫu CT01 ban hành kèm Thông tư 66/2023/TT-BCA ngày 17/11/2023 của Bộ trưởng
Bộ Công an (thay thế mẫu CT01 cũ trong Thông tư 55/2021/TT-BCA).

Layout reflects the official template fields:
  Kính gửi (1)
  1. Họ, chữ đệm và tên
  2. Ngày, tháng, năm sinh
  3. Giới tính
  4. Số định danh cá nhân
  5. Số điện thoại liên hệ
  6. Email
  7. Họ, chữ đệm và tên chủ hộ
  8. Mối quan hệ với chủ hộ
  9. Số định danh cá nhân của chủ hộ
  10. Nội dung đề nghị (2)
  11. Những thành viên trong hộ gia đình cùng thay đổi
  Signatures: Người kê khai, Ý kiến của chủ hộ, Ý kiến của chủ sở hữu
              chỗ ở hợp pháp (nếu có), Ý kiến của cha/mẹ/người giám hộ
              (nếu có).

Output is written to a private (non-public) storage root and served only via
authenticated download endpoints — see ``app.utils.private_storage``.
"""

from __future__ import annotations

import os
import tempfile
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.residence_declaration import ResidenceDeclaration
from app.domain.exceptions import NotFoundError
from app.utils.private_storage import ensure_subdir, store_relative_key


_FONT_NAME = "Ct01Font"
_FONT_REGISTERED: bool | None = None
_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "C:\\Windows\\Fonts\\arial.ttf",
    "C:\\Windows\\Fonts\\DejaVuSans.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
]

_PRIVATE_SUBDIR = "ct01"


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


def _rel_label(code: str) -> str:
    return {
        "CHỦ_HỘ": "Chủ hộ",
        "THUÊ": "Người thuê",
        "VỢ_CHỒNG": "Vợ/chồng",
        "CON": "Con",
        "KHÁC": "Khác",
    }.get(code, code)


def _gender_label(code: str | None) -> str:
    if not code:
        return ""
    c = code.strip().lower()
    if c in ("nam", "male", "m"):
        return "Nam"
    if c in ("nữ", "nu", "female", "f"):
        return "Nữ"
    return code


class Ct01ExportService:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def generate_ct01(self, decl: ResidenceDeclaration) -> str:
        """Generate CT01 PDF, return private storage key (e.g., ``ct01/CT01_42.pdf``).

        The returned key is NOT a URL. It is stored in DB and resolved server-side
        via :func:`app.utils.private_storage.resolve_private_path` when streamed
        through the authenticated download endpoint.
        """
        abs_dir = ensure_subdir(_PRIVATE_SUBDIR)

        room = await self.uow.rooms.get(decl.room_id)
        if not room:
            raise NotFoundError("Room", decl.room_id)

        landlord_profile = await self.uow.landlord_profile.get_singleton()

        occupant_rows = []
        declarer_data: dict | None = None
        for idx, occ in enumerate(decl.occupants, start=1):
            cust = await self.uow.customers.get(occ.customer_id)
            if not cust:
                continue
            row = {
                "stt": str(idx),
                "full_name": cust.full_name or "",
                "dob": cust.date_of_birth or "",
                "gender": _gender_label(cust.gender),
                "cccd": cust.cccd or "",
                "rel": _rel_label(occ.relationship_to_host),
                "phone": getattr(cust, "phone", "") or "",
                "email": getattr(cust, "email", "") or "",
            }
            occupant_rows.append(row)
            # First occupant doubles as the declarer (Người kê khai) when not
            # explicitly designated. CT01 uses one declarer per form.
            if declarer_data is None:
                declarer_data = row

        filename = f"CT01_{decl.declaration_id}.pdf"
        abs_path = os.path.join(abs_dir, filename)

        self._render_pdf(
            abs_path=abs_path,
            room_number=room.room_number,
            house_address=(landlord_profile.house_address if landlord_profile else None),
            host_name=(landlord_profile.full_name if landlord_profile else None),
            host_cccd=(landlord_profile.cccd if landlord_profile else None),
            declarer=declarer_data,
            occupant_rows=occupant_rows,
            declaration_date=decl.declaration_date or date.today(),
            place_of_filing=decl.place_of_filing,
            target_authority=decl.target_authority,
            notes=decl.notes,
        )

        return store_relative_key(_PRIVATE_SUBDIR, filename)

    def _render_pdf(
        self,
        abs_path: str,
        room_number: str,
        house_address: str | None,
        host_name: str | None,
        host_cccd: str | None,
        declarer: dict | None,
        occupant_rows: list[dict],
        declaration_date: date,
        notes: str | None,
        place_of_filing: str | None = None,
        target_authority: str | None = None,
    ):
        has_font = _register_font()
        font = _FONT_NAME if has_font else "Helvetica"

        styles = getSampleStyleSheet()
        normal = ParagraphStyle(
            "normal", parent=styles["Normal"], fontName=font, fontSize=10, leading=14,
        )
        small = ParagraphStyle(
            "small", parent=styles["Normal"], fontName=font, fontSize=8.5, leading=11,
        )
        title = ParagraphStyle(
            "title", parent=styles["Title"], fontName=font, fontSize=14,
            alignment=1, spaceAfter=4,
        )
        subtitle = ParagraphStyle(
            "subtitle", parent=styles["Normal"], fontName=font, fontSize=10,
            alignment=1, spaceAfter=4, italic=True,
        )
        center_b = ParagraphStyle(
            "centerb", parent=normal, alignment=1,
        )
        section = ParagraphStyle(
            "section", parent=normal, fontName=font, fontSize=10.5, spaceAfter=4,
        )
        underline = "_" * 40

        doc = SimpleDocTemplate(
            abs_path, pagesize=A4,
            leftMargin=18 * mm, rightMargin=18 * mm,
            topMargin=15 * mm, bottomMargin=15 * mm,
            title="CT01 - To khai thay doi thong tin cu tru",
        )

        elements = []

        # ── Header band: Mẫu CT01 (left) | Quốc hiệu (right) ───────────────
        header_left = Paragraph(
            "<b>Mẫu CT01</b><br/>ban hành kèm Thông tư số<br/>"
            "66/2023/TT-BCA ngày 17/11/2023<br/>của Bộ trưởng Bộ Công an",
            small,
        )
        header_right = Paragraph(
            "<b>CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM</b><br/>"
            "<b>Độc lập – Tự do – Hạnh phúc</b><br/>"
            "<i>—————</i>",
            center_b,
        )
        header_tbl = Table(
            [[header_left, header_right]],
            colWidths=[60 * mm, 110 * mm],
        )
        header_tbl.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (-1, -1), font),
        ]))
        elements.append(header_tbl)
        elements.append(Spacer(1, 12))

        # ── Title ───────────────────────────────────────────────────────────
        elements.append(Paragraph("TỜ KHAI THAY ĐỔI THÔNG TIN CƯ TRÚ", title))
        elements.append(Spacer(1, 6))

        # ── Kính gửi (1) ────────────────────────────────────────────────────
        kinh_gui_value = target_authority or underline
        elements.append(Paragraph(
            f"<b>Kính gửi <super>(1)</super>:</b> {kinh_gui_value}",
            normal,
        ))
        elements.append(Spacer(1, 6))

        # ── Declarer (1)–(6) ────────────────────────────────────────────────
        d = declarer or {}
        info_rows = [
            [Paragraph("<b>1.</b> Họ, chữ đệm và tên:", normal),
             Paragraph(d.get("full_name") or underline, normal)],
            [Paragraph("<b>2.</b> Ngày, tháng, năm sinh:", normal),
             Paragraph(d.get("dob") or underline, normal),
             Paragraph("<b>3.</b> Giới tính:", normal),
             Paragraph(d.get("gender") or underline, normal)],
            [Paragraph("<b>4.</b> Số định danh cá nhân:", normal),
             Paragraph(d.get("cccd") or underline, normal),
             Paragraph("<b>5.</b> Số điện thoại liên hệ:", normal),
             Paragraph(d.get("phone") or underline, normal)],
            [Paragraph("<b>6.</b> Email:", normal),
             Paragraph(d.get("email") or underline, normal),
             "", ""],
        ]
        # Render row-by-row with variable layouts
        elements.append(Table(
            [info_rows[0]], colWidths=[60 * mm, 110 * mm],
        ))
        for r in info_rows[1:3]:
            elements.append(Table(
                [r], colWidths=[55 * mm, 50 * mm, 30 * mm, 35 * mm],
            ))
        elements.append(Table(
            [[info_rows[3][0], info_rows[3][1]]], colWidths=[20 * mm, 150 * mm],
        ))
        elements.append(Spacer(1, 4))

        # ── Host (7)–(9) ────────────────────────────────────────────────────
        host_rows = [
            [Paragraph("<b>7.</b> Họ, chữ đệm và tên chủ hộ:", normal),
             Paragraph(host_name or underline, normal)],
            [Paragraph("<b>8.</b> Mối quan hệ với chủ hộ:", normal),
             Paragraph((d.get("rel") if d else "") or underline, normal)],
            [Paragraph("<b>9.</b> Số định danh cá nhân của chủ hộ:", normal),
             Paragraph(host_cccd or underline, normal)],
        ]
        for r in host_rows:
            elements.append(Table([r], colWidths=[68 * mm, 102 * mm]))
        elements.append(Spacer(1, 4))

        # ── Nội dung đề nghị (10) ──────────────────────────────────────────
        request_text = (
            notes
            or f"Đăng ký tạm trú tại địa chỉ: {house_address or '____'} – Phòng {room_number or '____'}."
        )
        elements.append(Paragraph(
            f"<b>10.</b> Nội dung đề nghị <super>(2)</super>: {request_text}",
            normal,
        ))
        elements.append(Spacer(1, 8))

        # ── Members table (11) ─────────────────────────────────────────────
        elements.append(Paragraph(
            "<b>11.</b> Những thành viên trong hộ gia đình cùng thay đổi:",
            section,
        ))
        elements.append(Spacer(1, 4))

        header = [
            "TT",
            "Họ, chữ đệm và tên",
            "Ngày, tháng, năm sinh",
            "Giới tính",
            "Số định danh cá nhân",
            "Mối quan hệ với chủ hộ",
        ]
        rows = [header]
        if occupant_rows:
            for r in occupant_rows:
                rows.append([
                    r["stt"], r["full_name"], r["dob"], r["gender"],
                    r["cccd"], r["rel"],
                ])
        else:
            rows.append(["—"] * 6)

        col_widths = [10 * mm, 45 * mm, 28 * mm, 18 * mm, 35 * mm, 34 * mm]
        members_tbl = Table(rows, colWidths=col_widths, repeatRows=1)
        members_tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("ALIGN", (3, 0), (3, -1), "CENTER"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        elements.append(members_tbl)
        elements.append(Spacer(1, 14))

        # ── Date line + 4 signature blocks ─────────────────────────────────
        place_label = place_of_filing or "……"
        date_line = Paragraph(
            f"<i>{place_label}, ngày {declaration_date.day:02d} tháng {declaration_date.month:02d} năm {declaration_date.year}</i>",
            ParagraphStyle("daterow", parent=normal, alignment=2),
        )
        elements.append(date_line)
        elements.append(Spacer(1, 6))

        sig_header = [
            Paragraph("<b>Ý KIẾN<br/>CỦA CHỦ HỘ <super>(3)</super></b>", center_b),
            Paragraph("<b>Ý KIẾN CỦA CHỦ SỞ HỮU<br/>CHỖ Ở HỢP PHÁP <super>(4)</super></b>", center_b),
            Paragraph("<b>Ý KIẾN CỦA CHA, MẸ<br/>HOẶC NGƯỜI GIÁM HỘ <super>(5)</super></b>", center_b),
            Paragraph("<b>NGƯỜI<br/>KÊ KHAI <super>(6)</super></b>", center_b),
        ]
        sig_sub = [Paragraph("<i>(Ký, ghi rõ họ tên)</i>", center_b)] * 4
        sig_tbl = Table(
            [sig_header, sig_sub],
            colWidths=[42.5 * mm, 42.5 * mm, 42.5 * mm, 42.5 * mm],
        )
        sig_tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
            ("BOTTOMPADDING", (0, 1), (-1, 1), 38),
        ]))
        elements.append(sig_tbl)
        elements.append(Spacer(1, 10))

        # ── Footnotes ──────────────────────────────────────────────────────
        footnotes = (
            "<b>Chú thích:</b><br/>"
            "(1) Cơ quan đăng ký cư trú.<br/>"
            "(2) Ghi rõ ràng, cụ thể nội dung đề nghị (ví dụ: đăng ký thường trú; "
            "đăng ký tạm trú; tách hộ; điều chỉnh thông tin cư trú; xác nhận thông tin về cư trú; "
            "khai báo thông tin về cư trú; gia hạn tạm trú).<br/>"
            "(3) Áp dụng đối với các trường hợp quy định tại khoản 2, khoản 3, khoản 4, khoản 5, "
            "khoản 6 Điều 20; khoản 1 Điều 25 Luật Cư trú.<br/>"
            "(4) Áp dụng đối với trường hợp quy định tại điểm a khoản 1 Điều 26 Luật Cư trú. "
            "Việc lấy ý kiến của chủ sở hữu chỗ ở hợp pháp được thực hiện theo các phương thức "
            "quy định tại điểm a, b, c khoản 1 Điều 26 Luật Cư trú.<br/>"
            "(5) Áp dụng đối với trường hợp người chưa thành niên, người hạn chế hành vi dân sự, "
            "người không đủ năng lực hành vi dân sự có thay đổi thông tin về cư trú.<br/>"
            "(6) Ghi rõ họ, chữ đệm và tên người kê khai.<br/>"
            "(7) Trường hợp lấy ý kiến đồng ý theo phương thức ghi rõ ý kiến vào Tờ khai này thì "
            "ghi rõ họ, chữ đệm, tên, số định danh cá nhân và ký, ghi rõ họ tên."
        )
        elements.append(Paragraph(footnotes, small))

        doc.build(elements)
