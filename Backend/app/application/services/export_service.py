"""Export service — generate Excel reports using UoW repositories."""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill

from app.application.unit_of_work import IUnitOfWork


def _style_header(ws, headers: list[str], row: int = 1):
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = thin_border


def _auto_width(ws):
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 18


class ExportService:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def export_revenue(self, year: int, quarter: int | None = None) -> io.BytesIO:
        wb = Workbook()
        ws = wb.active
        ws.title = f"Doanh thu {year}"
        _style_header(ws, ["Tháng", "Tổng hóa đơn", "Đã thu", "Chưa thu"])

        months = list(range(1, 13))
        if quarter:
            start = (quarter - 1) * 3 + 1
            months = list(range(start, start + 3))

        for m in months:
            total, paid = await self.uow.bills.monthly_totals(year, m)
            ws.append([m, total, paid, total - paid])

        _auto_width(ws)
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    async def export_bills(self, year: int, month: int | None = None) -> io.BytesIO:
        wb = Workbook()
        ws = wb.active
        ws.title = "Hóa đơn"
        _style_header(ws, ["Mã HĐ", "Tháng", "Năm", "Tổng tiền", "Trạng thái"])

        bills = await self.uow.bills.list_for_year_export(year, month)

        for b in bills:
            ws.append([
                b.bill_id, b.month, b.year, b.total_amount,
                "Đã thanh toán" if b.paid == 1 else "Chưa thanh toán",
            ])

        _auto_width(ws)
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    async def export_utilities(self, year: int) -> io.BytesIO:
        wb = Workbook()
        ws = wb.active
        ws.title = f"Điện nước {year}"
        _style_header(ws, ["Phòng", "Tháng", "Điện đầu", "Điện cuối", "Tiêu thụ điện",
                           "Nước đầu", "Nước cuối", "Tiêu thụ nước"])

        rows = await self.uow.utility_readings.list_for_year_export(year)
        for r in rows:
            ws.append([
                r.room_number or r.room_id,
                r.month,
                r.electric_start, r.electric_end, r.electric_end - r.electric_start,
                r.water_start, r.water_end, r.water_end - r.water_start,
            ])

        _auto_width(ws)
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    async def export_customers(self) -> io.BytesIO:
        wb = Workbook()
        ws = wb.active
        ws.title = "Khách thuê"
        _style_header(ws, ["Mã KH", "Họ tên", "SĐT", "Email", "CCCD", "Địa chỉ"])

        customers = await self.uow.customers.list_all()
        for c in customers:
            ws.append([c.customer_id, c.full_name, c.phone, c.email, c.cccd, c.address])

        _auto_width(ws)
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    async def export_rooms(self) -> io.BytesIO:
        wb = Workbook()
        ws = wb.active
        ws.title = "Phòng trọ"
        status_map = {0: "Trống", 1: "Đang thuê", 2: "Bảo trì"}
        _style_header(ws, ["Mã phòng", "Số phòng", "Giá", "Diện tích", "Địa chỉ", "Trạng thái"])

        rooms = await self.uow.rooms.list_all()
        for r in rooms:
            ws.append([r.room_id, r.room_number, r.price, r.area, r.address, status_map.get(r.status, "")])

        _auto_width(ws)
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output
