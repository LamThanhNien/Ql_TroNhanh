"""Dashboard router — thin layer delegating to query handlers."""

from dataclasses import asdict
from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.api.dependencies import get_uow, require_role
from app.application.queries.dashboard.get_revenue import GetRevenueHandler, GetRevenueQuery
from app.application.queries.dashboard.get_room_status import GetRoomStatusHandler, GetRoomStatusQuery
from app.application.queries.dashboard.get_summary import GetSummaryHandler, GetSummaryQuery
from app.application.queries.dashboard.get_unpaid_summary import GetUnpaidSummaryHandler, GetUnpaidSummaryQuery
from app.application.queries.dashboard.get_utility_chart import GetUtilityChartHandler, GetUtilityChartQuery
from app.application.services.export_service import ExportService
from app.application.unit_of_work import IUnitOfWork
from app.schemas.common import APIResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
async def get_summary(user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow)):
    result = await GetSummaryHandler(uow).handle(GetSummaryQuery())
    return APIResponse(data=asdict(result))


@router.get("/revenue")
async def get_revenue(
    year: int = Query(...), quarter: int | None = None,
    user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetRevenueHandler(uow).handle(GetRevenueQuery(year=year, quarter=quarter))
    return APIResponse(data=[asdict(r) for r in result])


@router.get("/room-status")
async def get_room_status(user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow)):
    result = await GetRoomStatusHandler(uow).handle(GetRoomStatusQuery())
    return APIResponse(data=asdict(result))


@router.get("/unpaid-summary")
async def get_unpaid_summary(user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow)):
    result = await GetUnpaidSummaryHandler(uow).handle(GetUnpaidSummaryQuery())
    return APIResponse(data=asdict(result))


@router.get("/utility-chart")
async def get_utility_chart(
    year: int = Query(...),
    user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetUtilityChartHandler(uow).handle(GetUtilityChartQuery(year=year))
    return APIResponse(data=[asdict(r) for r in result])


@router.get("/export")
async def export_report(
    type: str = Query(..., description="revenue, bills, utilities, customers, rooms"),
    year: int = Query(None),
    month: int | None = None,
    quarter: int | None = None,
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    export = ExportService(uow)
    effective_year = year or date.today().year

    if type == "revenue":
        output = await export.export_revenue(effective_year, quarter)
        filename = f"report_revenue_{effective_year}.xlsx"
    elif type == "bills":
        output = await export.export_bills(effective_year, month)
        filename = f"report_bills_{effective_year}.xlsx"
    elif type == "utilities":
        output = await export.export_utilities(effective_year)
        filename = f"report_utilities_{effective_year}.xlsx"
    elif type == "customers":
        output = await export.export_customers()
        filename = "report_customers.xlsx"
    elif type == "rooms":
        output = await export.export_rooms()
        filename = "report_rooms.xlsx"
    else:
        return APIResponse(success=False, message="Loại báo cáo không hợp lệ")

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
