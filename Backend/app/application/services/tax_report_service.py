"""VN 2026 tax reporting service — landlord-side GTGT + TNCN computation.

Legal sources (must be reviewed by a Vietnamese tax accountant before production
filings — implementation is a *configurable* model, not a legal opinion):

- Luật thuế Giá trị gia tăng 48/2024/QH15 (Quốc hội, hiệu lực 01/01/2026).
- Luật Thuế thu nhập cá nhân (sửa đổi 2025), điều khoản về hộ kinh doanh,
  cá nhân kinh doanh — áp dụng theo phương pháp khoán cho hoạt động cho thuê.
- Thông tư 18/2026/TT-BTC — mẫu biểu khai thuế từ kỳ 2026. Mã ngành 6810 dùng
  01/BĐS + 01/BK-BĐS; mã ngành lưu trú 5520/5590 dùng 01/CNKD.
- Thông tư 40/2021/TT-BTC — tỷ lệ GTGT/TNCN theo ngành nghề.

Two interpretations of *PIT base* once the annual revenue threshold is exceeded:

- ``EXCESS``  — TNCN = pit_rate × (annual_revenue − threshold).
                 Reading: phần thu nhập "vượt ngưỡng" mới chịu thuế. Áp dụng
                 nếu quan điểm là "miễn ngưỡng + thuế phần vượt".
- ``FULL``    — TNCN = pit_rate × annual_revenue (when annual_revenue > threshold).
                 Reading: nếu vượt ngưỡng thì toàn bộ doanh thu chịu thuế. Đây là
                 cách tính phổ biến mà cơ quan thuế Việt Nam áp dụng cho hộ kinh
                 doanh theo phương pháp khoán (Thông tư 40/2021/TT-BTC, Phụ lục).

Default is ``EXCESS`` (matches the docstring intent of the original 2026 reform
brief). The basis is settable per-tenant via ``system_config.tax_pit_basis``.
GTGT (VAT) is always computed on FULL period revenue when above threshold —
that interpretation is consistent across both readings.
"""

from __future__ import annotations

import csv
import io
import os
import tempfile
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from app.application.unit_of_work import IUnitOfWork
from app.domain.repositories.bill_repository import BillRevenueRow
from app.utils.private_storage import ensure_subdir, store_relative_key


_FONT_NAME = "TaxFont"
_FONT_REGISTERED: bool | None = None
_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "C:\\Windows\\Fonts\\arial.ttf",
    "C:\\Windows\\Fonts\\DejaVuSans.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
]


PIT_BASIS_EXCESS = "EXCESS"
PIT_BASIS_FULL = "FULL"
_VALID_PIT_BASIS = {PIT_BASIS_EXCESS, PIT_BASIS_FULL}

BUSINESS_CODE_BOARDING_HOUSE = "55203"
BUSINESS_CODE_SHORT_STAY = "5520"
BUSINESS_CODE_OTHER_LODGING = "5590"
# NOTE: BĐS (6810) form 01/BĐS + 01/BK-BĐS đã bị bỏ khỏi scope hệ thống —
# người dùng có nhu cầu BĐS phải dùng phần mềm thuế khác. Hệ thống chỉ hỗ
# trợ hộ kinh doanh lưu trú/nhà trọ (55203/5520/5590).
VALID_TAX_BUSINESS_CODES = {
    BUSINESS_CODE_BOARDING_HOUSE,
    BUSINESS_CODE_SHORT_STAY,
    BUSINESS_CODE_OTHER_LODGING,
}

@dataclass(frozen=True)
class TaxFormProfile:
    business_code: str
    business_name: str
    primary_form: str
    appendix_forms: tuple[str, ...]
    vat_rate: float
    pit_rate: float
    law_reference: str

def tax_profile_for_business_code(business_code: str | None) -> TaxFormProfile:
    code = (business_code or BUSINESS_CODE_BOARDING_HOUSE).strip() or BUSINESS_CODE_BOARDING_HOUSE
    if code == BUSINESS_CODE_BOARDING_HOUSE:
        return TaxFormProfile(
            business_code=code,
            business_name="55203 - Nhà trọ, phòng trọ và cơ sở lưu trú tương tự",
            primary_form="01/CNKD",
            appendix_forms=(),
            vat_rate=0.05,
            pit_rate=0.02,
            law_reference="TT18/2026/TT-BTC mẫu 01/CNKD; TT40/2021/TT-BTC tỷ lệ dịch vụ lưu trú (VSIC 55203 — nhánh con 5520)",
        )
    if code == BUSINESS_CODE_SHORT_STAY:
        return TaxFormProfile(
            business_code=code,
            business_name="5520 - Dịch vụ lưu trú ngắn ngày",
            primary_form="01/CNKD",
            appendix_forms=(),
            vat_rate=0.05,
            pit_rate=0.02,
            law_reference="TT18/2026/TT-BTC mẫu 01/CNKD; TT40/2021/TT-BTC tỷ lệ dịch vụ lưu trú",
        )
    if code == BUSINESS_CODE_OTHER_LODGING:
        return TaxFormProfile(
            business_code=code,
            business_name="5590 - Cơ sở lưu trú khác",
            primary_form="01/CNKD",
            appendix_forms=(),
            vat_rate=0.05,
            pit_rate=0.02,
            law_reference="TT18/2026/TT-BTC mẫu 01/CNKD; TT40/2021/TT-BTC tỷ lệ dịch vụ lưu trú",
        )
    raise ValueError(
        "tax_business_code phải là 55203, 5520 hoặc 5590. Mã 6810 (BĐS) "
        "không còn hỗ trợ — vui lòng dùng phần mềm thuế chuyên dụng."
    )

def _slug_form_code(form_code: str) -> str:
    return (
        form_code
        .replace("/", "_")
        .replace("Đ", "D")
        .replace("đ", "d")
        .replace("-", "_")
    )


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


def _fmt_money(v: float) -> str:
    try:
        return f"{v:,.0f} VND"
    except Exception:
        return str(v)


@dataclass
class ContractRevenue:
    contract_id: int
    room_number: str
    customer_name: str | None
    subtotal: float
    vat_passthrough: float
    paid_amount: float


@dataclass
class TaxSummary:
    year: int
    quarter: int | None
    threshold: int
    vat_rate: float
    pit_rate: float
    pit_basis: str
    revenue_subtotal: float
    vat_passthrough_collected: float
    above_threshold: bool
    vat_owed: float
    pit_owed: float
    total_tax_owed: float
    progress_to_threshold: float  # 0..1
    business_code: str
    business_name: str
    primary_form: str
    appendix_forms: tuple[str, ...]
    law_reference: str
    # ── First / next declaration tracking ──────────────────────────────────
    # True = landlord chưa khai lần đầu → tờ này phải là "tờ khai lần đầu"
    # False = đã khai lần đầu → các tờ sau phải là "tờ khai tiếp theo"
    is_first_declaration: bool = True
    # Số + ngày tờ khai lần đầu (chỉ có khi đã khai)
    first_declaration_date: object = None
    first_declaration_no: str | None = None
    # Loại tờ khai gợi ý (FIRST khi is_first_declaration=True else SUPPLEMENT)
    suggested_kind: str = "FIRST"
    contracts: list[ContractRevenue] = field(default_factory=list)


_PRIVATE_SUBDIR = "tax"


def _to_dec(x) -> Decimal:
    """Lossless float→Decimal via ``str()`` to avoid binary-noise (e.g. 0.1
    becoming 0.10000000000000000555…). All tax arithmetic must use Decimal."""
    if isinstance(x, Decimal):
        return x
    return Decimal(str(x or 0))


def _round_vnd(x: Decimal) -> Decimal:
    """Round to whole VND (no fractional currency). Half-up matches the
    conservative rounding rule the tax authority expects on declarations."""
    return x.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def compute_tax(
    period_revenue: float,
    annual_revenue: float,
    threshold: int,
    vat_rate: float,
    pit_rate: float,
    pit_basis: str = PIT_BASIS_EXCESS,
) -> tuple[float, float, bool]:
    """Pure function: compute VAT + PIT owed for period given annual revenue.

    Returns ``(vat_owed, pit_owed, above_threshold)`` as floats (for backwards
    compatibility with callers/UI), but all internal arithmetic is Decimal to
    avoid binary-float rounding drift across declarations (TT78/2026 requires
    amounts to match across primary form + appendix down to the VND).

    Args / logic unchanged. See module docstring for legal sources.
    """
    if pit_basis not in _VALID_PIT_BASIS:
        raise ValueError(f"pit_basis must be one of {_VALID_PIT_BASIS}, got {pit_basis!r}")

    period_d = _to_dec(period_revenue)
    annual_d = _to_dec(annual_revenue)
    threshold_d = _to_dec(threshold)

    if annual_d <= threshold_d or annual_d <= 0:
        return 0.0, 0.0, False

    vat_rate_d = _to_dec(vat_rate)
    pit_rate_d = _to_dec(pit_rate)

    vat_owed = _round_vnd(period_d * vat_rate_d)

    if pit_basis == PIT_BASIS_EXCESS:
        pit_base_annual = max(Decimal(0), annual_d - threshold_d)
    else:  # FULL
        pit_base_annual = annual_d

    pit_annual = pit_base_annual * pit_rate_d
    share = (period_d / annual_d) if annual_d > 0 else Decimal(0)
    pit_owed = _round_vnd(pit_annual * share)
    return float(vat_owed), float(pit_owed), True


class TaxReportService:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def _fetch_revenue(self, year: int, quarter: int | None) -> list[BillRevenueRow]:
        months: tuple[int, ...] | None = None
        if quarter:
            months = {1: (1, 2, 3), 2: (4, 5, 6), 3: (7, 8, 9), 4: (10, 11, 12)}[quarter]
        return await self.uow.bills.list_revenue_rows(year=year, months=months)

    async def compute_summary(self, year: int, quarter: int | None = None) -> TaxSummary:
        config = await self.uow.config.get_config()
        profile = tax_profile_for_business_code(getattr(config, "tax_business_code", None) if config else None)
        threshold = int(getattr(config, "tax_threshold_vnd", None) or 500_000_000)
        vat_rate = profile.vat_rate
        pit_rate = profile.pit_rate
        pit_basis = (getattr(config, "tax_pit_basis", None) or PIT_BASIS_EXCESS)
        if pit_basis not in _VALID_PIT_BASIS:
            pit_basis = PIT_BASIS_EXCESS

        rows = await self._fetch_revenue(year, quarter)

        # Accumulate per-contract revenue in Decimal to prevent binary-float
        # drift when many bills sum together.
        contract_agg: dict[int, ContractRevenue] = {}
        per_contract_dec: dict[int, tuple[Decimal, Decimal, Decimal]] = {}
        for row in rows:
            sub_d = _to_dec(row.subtotal_amount)
            if sub_d == 0:
                sub_d = _to_dec(row.total_amount) - _to_dec(row.vat_amount)
            vat_coll_d = _to_dec(row.vat_amount)
            paid_d = _to_dec(row.total_amount) if row.paid == 1 else Decimal(0)

            if row.contract_id not in contract_agg:
                contract_agg[row.contract_id] = ContractRevenue(
                    contract_id=row.contract_id,
                    room_number=row.room_number,
                    customer_name=None,
                    subtotal=0.0,
                    vat_passthrough=0.0,
                    paid_amount=0.0,
                )
                per_contract_dec[row.contract_id] = (Decimal(0), Decimal(0), Decimal(0))
            s, v, p = per_contract_dec[row.contract_id]
            per_contract_dec[row.contract_id] = (s + sub_d, v + vat_coll_d, p + paid_d)

        # Materialize per-contract numbers (rounded to VND) into ContractRevenue.
        for cid, (s, v, p) in per_contract_dec.items():
            cr = contract_agg[cid]
            cr.subtotal = float(_round_vnd(s))
            cr.vat_passthrough = float(_round_vnd(v))
            cr.paid_amount = float(_round_vnd(p))

        # Resolve customer names
        for cr in contract_agg.values():
            contract = await self.uow.contracts.get(cr.contract_id)
            if contract:
                cust = await self.uow.customers.get(contract.customer_id)
                if cust:
                    cr.customer_name = cust.full_name

        revenue_d = sum(per_contract_dec[cid][0] for cid in per_contract_dec) or Decimal(0)
        vat_collected_d = sum(per_contract_dec[cid][1] for cid in per_contract_dec) or Decimal(0)
        revenue = float(_round_vnd(revenue_d))
        vat_collected = float(_round_vnd(vat_collected_d))

        # For PIT threshold check, use ANNUAL revenue (not quarterly)
        annual_rows = rows if quarter is None else await self._fetch_revenue(year, None)
        annual_d = Decimal(0)
        for r in annual_rows:
            sub_d = _to_dec(r.subtotal_amount)
            if sub_d == 0:
                sub_d = _to_dec(r.total_amount) - _to_dec(r.vat_amount)
            annual_d += sub_d
        annual_revenue = float(_round_vnd(annual_d))

        vat_owed, pit_owed, above = compute_tax(
            period_revenue=revenue,
            annual_revenue=annual_revenue,
            threshold=threshold,
            vat_rate=vat_rate,
            pit_rate=pit_rate,
            pit_basis=pit_basis,
        )

        progress = min(1.0, annual_revenue / threshold) if threshold > 0 else 0.0

        # ── Detect first vs follow-up declaration from landlord profile ────
        landlord_profile = await self.uow.landlord_profile.get_singleton()
        first_date = getattr(landlord_profile, "first_declaration_date", None) if landlord_profile else None
        first_no = getattr(landlord_profile, "first_declaration_no", None) if landlord_profile else None
        is_first = not (first_date and first_no)
        suggested_kind = "FIRST" if is_first else "SUPPLEMENT"

        return TaxSummary(
            year=year,
            quarter=quarter,
            threshold=threshold,
            vat_rate=vat_rate,
            pit_rate=pit_rate,
            pit_basis=pit_basis,
            revenue_subtotal=revenue,
            vat_passthrough_collected=vat_collected,
            above_threshold=above,
            vat_owed=vat_owed,
            pit_owed=pit_owed,
            total_tax_owed=vat_owed + pit_owed,
            progress_to_threshold=progress,
            business_code=profile.business_code,
            business_name=profile.business_name,
            primary_form=profile.primary_form,
            appendix_forms=profile.appendix_forms,
            law_reference=getattr(config, "tax_law_reference", None) or profile.law_reference,
            is_first_declaration=is_first,
            first_declaration_date=first_date,
            first_declaration_no=first_no,
            suggested_kind=suggested_kind,
            contracts=list(contract_agg.values()),
        )

    async def export_revenue_csv(self, year: int) -> bytes:
        summary = await self.compute_summary(year, quarter=None)
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Năm:", year])
        w.writerow(["Ngưỡng:", summary.threshold])
        w.writerow(["Mã ngành:", summary.business_code])
        w.writerow(["Mẫu tờ khai:", summary.primary_form])
        w.writerow(["Cơ sở tính TNCN:", summary.pit_basis])
        w.writerow([])
        w.writerow([
            "Hợp đồng", "Phòng", "Khách thuê",
            "Doanh thu (VND)", "VAT pass-through", "Đã thanh toán đủ",
        ])
        for c in summary.contracts:
            w.writerow([c.contract_id, c.room_number, c.customer_name or "",
                        f"{c.subtotal:.0f}", f"{c.vat_passthrough:.0f}", f"{c.paid_amount:.0f}"])
        w.writerow([])
        w.writerow(["Tổng doanh thu", f"{summary.revenue_subtotal:.0f}"])
        w.writerow(["Vượt ngưỡng?", "CÓ" if summary.above_threshold else "KHÔNG"])
        w.writerow(["GTGT phải nộp", f"{summary.vat_owed:.0f}"])
        w.writerow(["TNCN phải nộp", f"{summary.pit_owed:.0f}"])
        w.writerow(["Tổng thuế", f"{summary.total_tax_owed:.0f}"])
        return ("﻿" + buf.getvalue()).encode("utf-8")

    async def export_tax_declaration_pdf(
        self,
        year: int,
        quarter: int | None = None,
        form_code: str | None = None,
    ) -> str:
        """Render selected tax declaration PDF; return private storage key.

        Uses an atomic temp-file -> rename so a mid-render exception cannot leave a
        truncated PDF on disk. Supported forms: primary selected form, 01/BK-BĐS,
        and 01/TKN-CNKD for non-taxable/under-threshold declarations.
        """
        abs_dir = ensure_subdir(_PRIVATE_SUBDIR)
        summary = await self.compute_summary(year, quarter)
        wanted = form_code or summary.primary_form
        allowed = {summary.primary_form, "01/TKN-CNKD", *summary.appendix_forms}
        if wanted not in allowed:
            raise ValueError(f"Mẫu {wanted} không phù hợp với mã ngành {summary.business_code}")

        filename = f"{_slug_form_code(wanted)}_{year}" + (f"_Q{quarter}" if quarter else "") + ".pdf"
        final_path = os.path.join(abs_dir, filename)

        # Landlord profile + declaration metadata
        landlord_name = ""
        landlord_cccd = ""
        landlord_address = ""
        profile = await self.uow.landlord_profile.get_singleton()
        if profile:
            landlord_name = profile.full_name or ""
            landlord_cccd = profile.cccd or ""
            landlord_address = profile.permanent_address or profile.address or ""
        config = await self.uow.config.get_config()
        configured_kind = (getattr(config, "tax_declaration_kind", None) or "FIRST").upper()
        # Auto-flip: nếu landlord ĐÃ khai lần đầu (first_declaration_date/no
        # populated) thì các tờ sau là "tiếp theo" → SUPPLEMENT. Override config
        # FIRST default unless user explicitly chose SUPPLEMENT.
        effective_kind = "SUPPLEMENT" if not summary.is_first_declaration else configured_kind
        tax_meta = {
            "tax_authority_name": getattr(config, "tax_authority_name", None) or "",
            "tax_authority_code": getattr(config, "tax_authority_code", None) or "",
            "tax_declaration_kind": effective_kind,
            "tax_declaration_supplement_no": getattr(config, "tax_declaration_supplement_no", None),
            "tax_business_address": getattr(config, "tax_business_address", None) or landlord_address,
            "tax_business_district": getattr(config, "tax_business_district", None) or "",
            "tax_business_province": getattr(config, "tax_business_province", None) or "",
            # Reference to "tờ khai lần đầu" — required on every follow-up filing.
            "first_declaration_date": summary.first_declaration_date,
            "first_declaration_no": summary.first_declaration_no,
            "is_first_declaration": summary.is_first_declaration,
        }

        tmp_fd, tmp_path = tempfile.mkstemp(
            prefix=f".{filename}.", suffix=".tmp", dir=abs_dir,
        )
        os.close(tmp_fd)
        try:
            self._render_01_tts(
                tmp_path, summary, year, quarter, wanted,
                landlord_name, landlord_cccd, landlord_address, tax_meta,
            )
            os.replace(tmp_path, final_path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

        return store_relative_key(_PRIVATE_SUBDIR, filename)

    async def export_01_tts_pdf(self, year: int, quarter: int | None = None) -> str:
        """Legacy compatibility wrapper. Use ``export_tax_declaration_pdf``."""
        return await self.export_tax_declaration_pdf(year=year, quarter=quarter)

    def _render_01_tts(
        self,
        abs_path: str,
        summary: TaxSummary,
        year: int,
        quarter: int | None,
        form_code: str,
        landlord_name: str,
        landlord_cccd: str,
        landlord_address: str,
        tax_meta: dict,
    ):
        has_font = _register_font()
        font = _FONT_NAME if has_font else "Helvetica"

        styles = getSampleStyleSheet()
        normal = ParagraphStyle("n", parent=styles["Normal"], fontName=font, fontSize=10, leading=13)
        title = ParagraphStyle("t", parent=styles["Title"], fontName=font, fontSize=13, alignment=1, spaceAfter=8)
        center = ParagraphStyle("c", parent=normal, alignment=1)

        doc = SimpleDocTemplate(
            abs_path, pagesize=A4,
            leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
        )

        elements = []
        elements.append(Paragraph("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", center))
        elements.append(Paragraph("<b>Độc lập – Tự do – Hạnh phúc</b>", center))
        elements.append(Spacer(1, 10))
        form_titles = {
            "01/BĐS": "TỜ KHAI THUẾ ĐỐI VỚI HOẠT ĐỘNG CHO THUÊ BẤT ĐỘNG SẢN",
            "01/BK-BĐS": "BẢNG KÊ HOẠT ĐỘNG CHO THUÊ BẤT ĐỘNG SẢN",
            "01/CNKD": "TỜ KHAI THUẾ ĐỐI VỚI HỘ KINH DOANH, CÁ NHÂN KINH DOANH",
            "01/TKN-CNKD": "TỜ KHAI THUẾ NĂM DÀNH CHO CÁ NHÂN KINH DOANH KHÔNG PHÁT SINH THUẾ",
        }
        elements.append(Paragraph(f"<b>{form_titles.get(form_code, form_code)}</b>", title))
        elements.append(Paragraph(f"(Mẫu {form_code} – {summary.law_reference})", center))
        period = f"Quý {quarter}/{year}" if quarter else f"Năm {year}"
        elements.append(Paragraph(f"Kỳ tính thuế: <b>{period}</b>", center))
        elements.append(Spacer(1, 12))

        kind = tax_meta.get("tax_declaration_kind")
        if kind == "SUPPLEMENT":
            kind_label = f"Bổ sung lần {tax_meta.get('tax_declaration_supplement_no') or 1}"
        else:
            kind_label = "Lần đầu"

        info = [
            ["Mẫu tờ khai:", form_code],
            ["Mã ngành đã đăng ký:", summary.business_name],
            ["Họ tên người nộp thuế:", landlord_name or "____________________"],
            ["MST/CCCD:", landlord_cccd or "____________________"],
            ["Địa chỉ:", landlord_address or "____________________"],
            ["Địa điểm kinh doanh/cho thuê:", tax_meta.get("tax_business_address") or "____________________"],
            ["Quận/Huyện:", tax_meta.get("tax_business_district") or "____________________"],
            ["Tỉnh/Thành phố:", tax_meta.get("tax_business_province") or "____________________"],
            ["Cơ quan thuế quản lý:", tax_meta.get("tax_authority_name") or "____________________"],
            ["Mã cơ quan thuế:", tax_meta.get("tax_authority_code") or "____________________"],
            ["Loại tờ khai:", kind_label],
        ]
        # Reference to "tờ khai lần đầu" required on every follow-up filing.
        if kind == "SUPPLEMENT":
            first_no = tax_meta.get("first_declaration_no") or "____________________"
            first_date = tax_meta.get("first_declaration_date")
            first_date_str = (
                f"{first_date.day:02d}/{first_date.month:02d}/{first_date.year}"
                if first_date
                else "____________________"
            )
            info.append(["Số tờ khai lần đầu:", first_no])
            info.append(["Ngày tờ khai lần đầu:", first_date_str])
        info_tbl = Table(info, colWidths=[45 * mm, 125 * mm])
        info_tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(info_tbl)
        elements.append(Spacer(1, 12))

        # Contracts table
        elements.append(Paragraph("<b>I. BẢNG KÊ HỢP ĐỒNG CHO THUÊ</b>", normal))
        header = ["STT", "HĐ", "Phòng", "Khách thuê", "Doanh thu", "VAT pass-through"]
        data = [header]
        for i, c in enumerate(summary.contracts, 1):
            data.append([
                str(i), str(c.contract_id), c.room_number, c.customer_name or "",
                _fmt_money(c.subtotal), _fmt_money(c.vat_passthrough),
            ])
        tbl = Table(data, colWidths=[10 * mm, 15 * mm, 20 * mm, 50 * mm, 35 * mm, 35 * mm], repeatRows=1)
        tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ALIGN", (4, 1), (5, -1), "RIGHT"),
        ]))
        elements.append(tbl)
        elements.append(Spacer(1, 14))

        # Tax calculation
        elements.append(Paragraph("<b>II. XÁC ĐỊNH SỐ THUẾ PHẢI NỘP</b>", normal))
        if summary.pit_basis == PIT_BASIS_FULL:
            pit_label = f"Thuế TNCN ({int(summary.pit_rate * 100)}% × toàn bộ doanh thu)"
        else:
            pit_label = f"Thuế TNCN ({int(summary.pit_rate * 100)}% × phần vượt ngưỡng)"
        calc = [
            ["Chỉ tiêu", "Số tiền"],
            ["Tổng doanh thu chịu thuế (kỳ)", _fmt_money(summary.revenue_subtotal)],
            ["Ngưỡng miễn thuế/năm (Luật GTGT 48/2024)", _fmt_money(summary.threshold)],
            ["Doanh thu vượt ngưỡng?", "CÓ" if summary.above_threshold else "KHÔNG"],
            ["Cơ sở tính TNCN", summary.pit_basis],
            [f"Thuế GTGT ({int(summary.vat_rate * 100)}% × doanh thu)", _fmt_money(summary.vat_owed)],
            [pit_label, _fmt_money(summary.pit_owed)],
            ["Tổng số thuế phải nộp", _fmt_money(summary.total_tax_owed)],
        ]
        calc_tbl = Table(calc, colWidths=[110 * mm, 55 * mm])
        calc_tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("BACKGROUND", (0, -1), (-1, -1), colors.whitesmoke),
            ("FONTNAME", (0, -1), (-1, -1), font),
        ]))
        elements.append(calc_tbl)
        elements.append(Spacer(1, 14))

        elements.append(Paragraph(
            "<i>Tôi cam đoan số liệu kê khai trên là đúng sự thật và chịu trách nhiệm trước pháp luật.</i>",
            normal,
        ))
        elements.append(Spacer(1, 18))

        sig = [[Paragraph("<i>Người nộp thuế</i><br/>(Ký, ghi rõ họ tên)", center),
                Paragraph("<i>Xác nhận của Cơ quan thuế</i><br/>(Ký, đóng dấu)", center)]]
        sig_tbl = Table(sig, colWidths=[85 * mm, 85 * mm])
        sig_tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 40),
        ]))
        elements.append(sig_tbl)

        doc.build(elements)
