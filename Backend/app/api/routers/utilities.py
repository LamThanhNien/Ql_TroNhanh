"""Utilities (điện nước) router — thin layer delegating to command/query handlers."""

from __future__ import annotations

import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_uow, require_role
from app.application.services.audit_logger import AuditLogger
from app.application.commands.utilities.crud import (
    BulkCreateReadingsCommand, BulkCreateReadingsHandler,
    CreateReadingCommand, CreateReadingHandler,
    DeleteReadingCommand, DeleteReadingHandler,
    UpdateReadingCommand, UpdateReadingHandler,
)
from app.application.queries.utilities.get_readings import (
    GetReadingHandler, GetReadingQuery, GetReadingsHandler, GetReadingsQuery,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.utility_reading import UtilityReading
from app.domain.exceptions import ConflictError, NotFoundError
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.so_dien_nuoc import SoDienNuocCreate, SoDienNuocUpdate, SoDienNuocBulk
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/so-dien-nuoc", tags=["Utilities (Điện nước)"])


EXCEL_HEADERS = [
    "room_id", "room_number", "month", "year",
    "electric_start", "electric_end", "water_start", "water_end",
]

def _reading_dict(r):
    return {
        "id": r.id, "room_id": r.room_id,
        "month": r.month, "year": r.year,
        "electric_start": r.electric_start, "electric_end": r.electric_end,
        "water_start": r.water_start, "water_end": r.water_end,
        "electric_usage": max(0.0, r.electric_end - r.electric_start),
        "water_usage": max(0.0, r.water_end - r.water_start),
        "source": getattr(r, "source", "MANUAL"),
        "confirmation_status": getattr(r, "confirmation_status", "CONFIRMED"),
        "confirmed_at": str(r.confirmed_at) if getattr(r, "confirmed_at", None) else None,
        "created_date": str(r.created_date) if r.created_date else None,
    }

def _style_excel_header(ws):
    fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    font = Font(bold=True, color="FFFFFF")
    for idx, header in enumerate(EXCEL_HEADERS, start=1):
        cell = ws.cell(row=1, column=idx, value=header)
        cell.fill = fill
        cell.font = font
        ws.column_dimensions[cell.column_letter].width = 18

def _number(value, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Giá trị chỉ số không hợp lệ: {value}") from exc

def _command_to_reading(command: CreateReadingCommand) -> UtilityReading:
    return UtilityReading(
        id=None,
        room_id=command.room_id,
        month=command.month,
        year=command.year,
        electric_start=command.electric_start,
        electric_end=command.electric_end,
        water_start=command.water_start,
        water_end=command.water_end,
    )


@router.get("")
async def list_readings(
    page: int = 1, page_size: int = 20,
    month: int | None = None, year: int | None = None,
    room_id: int | None = None,
    user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetReadingsHandler(uow).handle(GetReadingsQuery(
        page=page, page_size=page_size, room_id=room_id, month=month, year=year,
    ))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[_reading_dict(r) for r in result.readings],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/import-template")
async def download_import_template(
    month: int,
    year: int,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    if month < 1 or month > 12 or year < 2000:
        raise HTTPException(status_code=400, detail="Tháng/năm không hợp lệ")

    wb = Workbook()
    ws = wb.active
    ws.title = "Chi so"
    _style_excel_header(ws)

    rooms = await uow.rooms.list_all()
    for room in rooms:
        ws.append([room.room_id, room.room_number, month, year, None, None, None, None])

    guide = wb.create_sheet("Huong dan")
    guide.append(["Cách ghi mẫu"])
    guide.append(["Không sửa room_id, room_number, month, year."])
    guide.append(["Nhập electric_end và water_end là chỉ số chốt kỳ."])
    guide.append(["electric_start, water_start là chỉ số đầu kỳ; có thể để trống nếu chưa cần đồng bộ."])
    guide.append(["Ví dụ: phòng P101, điện đầu 100, điện cuối 150, nước đầu 10, nước cuối 15."])
    guide.column_dimensions["A"].width = 95

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    filename = f"mau_nhap_dien_nuoc_{month:02d}_{year}.xlsx"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@router.post("/import-excel")
async def import_excel(
    file: UploadFile = File(...),
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Vui lòng tải file .xlsx")
    try:
        wb = load_workbook(io.BytesIO(await file.read()), data_only=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="File Excel không đọc được") from exc

    ws = wb["Chi so"] if "Chi so" in wb.sheetnames else wb.active
    headers = [str(c.value or "").strip() for c in ws[1]]
    header_index = {name: idx for idx, name in enumerate(headers)}
    missing = [h for h in EXCEL_HEADERS if h not in header_index]
    if missing:
        raise HTTPException(status_code=400, detail=f"Thiếu cột: {', '.join(missing)}")

    imported = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not any(row):
            continue
        room_id = row[header_index["room_id"]]
        month = row[header_index["month"]]
        year = row[header_index["year"]]
        electric_end = row[header_index["electric_end"]]
        water_end = row[header_index["water_end"]]
        if room_id is None or month is None or year is None:
            continue
        if electric_end is None or water_end is None:
            continue
        command = CreateReadingCommand(
            room_id=int(room_id),
            month=int(month),
            year=int(year),
            electric_start=_number(row[header_index["electric_start"]]),
            electric_end=_number(electric_end),
            water_start=_number(row[header_index["water_start"]]),
            water_end=_number(water_end),
        )
        existing = await uow.utility_readings.find_by_room_month(command.room_id, command.month, command.year)
        if existing:
            existing.electric_start = command.electric_start
            existing.electric_end = command.electric_end
            existing.water_start = command.water_start
            existing.water_end = command.water_end
            saved = await uow.utility_readings.update(existing)
        else:
            saved = await uow.utility_readings.add(_command_to_reading(command))
        imported.append(saved)

    if not imported:
        raise HTTPException(status_code=400, detail="Không có dòng hợp lệ để import")

    await AuditLogger(uow).log(
        action="IMPORT_UTILITY_EXCEL",
        actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        target_type="utility_reading",
        description=f"Import chỉ số điện nước từ Excel: {len(imported)} bản ghi",
    )
    await uow.commit()
    return APIResponse(
        message=f"Đã import {len(imported)} bản ghi",
        data={"created": len(imported), "records": [_reading_dict(r) for r in imported]},
    )

@router.get("/{record_id}")
async def get_reading(record_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    try:
        reading = await GetReadingHandler(uow).handle(GetReadingQuery(reading_id=record_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Bản ghi không tồn tại")
    return APIResponse(data=_reading_dict(reading))

@router.patch("/{record_id}/confirm-iot")
async def confirm_iot_reading(
    record_id: int,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    reading = await uow.utility_readings.get(record_id)
    if not reading:
        raise HTTPException(status_code=404, detail="Bản ghi không tồn tại")
    reading.source = "IOT"
    reading.confirmation_status = "CONFIRMED"
    reading.confirmed_at = datetime.now(timezone.utc)
    saved = await uow.utility_readings.update(reading)
    await AuditLogger(uow).log(
        action="CONFIRM_IOT_UTILITY_READING",
        actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        target_type="utility_reading", target_id=saved.id,
        description=f"Xác nhận chỉ số IoT #{saved.id} phòng #{saved.room_id}",
    )
    await uow.commit()
    return APIResponse(message="Đã xác nhận chỉ số IoT", data=_reading_dict(saved))

@router.get("/room/{room_id}")
async def get_room_readings(room_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    readings = await uow.utility_readings.list_by_room(room_id)
    return APIResponse(data=[_reading_dict(r) for r in readings])


@router.post("")
async def create_reading(
    data: SoDienNuocCreate, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        reading = await CreateReadingHandler(uow).handle(CreateReadingCommand(
            room_id=data.room_id, month=data.month, year=data.year,
            electric_start=data.electric_start, electric_end=data.electric_end,
            water_start=data.water_start, water_end=data.water_end,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except ConflictError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Tạo bản ghi thành công", data=_reading_dict(reading))


@router.put("/{record_id}")
async def update_reading(
    record_id: int, data: SoDienNuocUpdate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        reading = await UpdateReadingHandler(uow).handle(UpdateReadingCommand(
            id=record_id, **data.model_dump(exclude_unset=True),
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Bản ghi không tồn tại")
    return APIResponse(message="Cập nhật thành công", data=_reading_dict(reading))


@router.delete("/{record_id}")
async def delete_reading(
    record_id: int, user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await DeleteReadingHandler(uow).handle(DeleteReadingCommand(
            id=record_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Bản ghi không tồn tại")
    return APIResponse(message="Xóa bản ghi thành công")


@router.post("/bulk")
async def bulk_create(
    data: SoDienNuocBulk, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    records = [
        CreateReadingCommand(
            room_id=r.room_id, month=data.month, year=data.year,
            electric_start=r.electric_start, water_start=r.water_start,
            electric_end=r.electric_end, water_end=r.water_end,
        )
        for r in data.records
    ]
    try:
        result = await BulkCreateReadingsHandler(uow).handle(BulkCreateReadingsCommand(
            records=records,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except ConflictError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message=f"Đã tạo {len(result)} bản ghi", data=[_reading_dict(r) for r in result])
