"""Tax reporting router — VN 2026 GTGT + TNCN for landlord."""

from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response

from app.api.dependencies import get_uow, require_role
from app.application.services.tax_report_service import TaxReportService
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.schemas.common import APIResponse
from app.utils.private_storage import resolve_private_path


router = APIRouter(prefix="/tax", tags=["Tax Reporting"])


@router.get("/summary")
async def get_tax_summary(
    year: int,
    quarter: int | None = None,
    user: Account = Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    if quarter is not None and quarter not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="quarter phải 1-4")
    svc = TaxReportService(uow)
    try:
        summary = await svc.compute_summary(year=year, quarter=quarter)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return APIResponse(data={
        "year": summary.year,
        "quarter": summary.quarter,
        "threshold": summary.threshold,
        "vat_rate": summary.vat_rate,
        "pit_rate": summary.pit_rate,
        "pit_basis": summary.pit_basis,
        "business_code": summary.business_code,
        "business_name": summary.business_name,
        "primary_form": summary.primary_form,
        "appendix_forms": list(summary.appendix_forms),
        "law_reference": summary.law_reference,
        "revenue_subtotal": summary.revenue_subtotal,
        "vat_passthrough_collected": summary.vat_passthrough_collected,
        "above_threshold": summary.above_threshold,
        "vat_owed": summary.vat_owed,
        "pit_owed": summary.pit_owed,
        "total_tax_owed": summary.total_tax_owed,
        "progress_to_threshold": summary.progress_to_threshold,
        "is_first_declaration": summary.is_first_declaration,
        "first_declaration_date": str(summary.first_declaration_date) if summary.first_declaration_date else None,
        "first_declaration_no": summary.first_declaration_no,
        "suggested_kind": summary.suggested_kind,
        "contracts": [{
            "contract_id": c.contract_id,
            "room_number": c.room_number,
            "customer_name": c.customer_name,
            "subtotal": c.subtotal,
            "vat_passthrough": c.vat_passthrough,
            "paid_amount": c.paid_amount,
        } for c in summary.contracts],
    })


async def _send_tax_pdf(
    rel_key: str,
    filename: str,
):
    abs_path = resolve_private_path(rel_key)
    if not abs_path or not os.path.exists(abs_path):
        raise HTTPException(status_code=500, detail="Không thể tạo file PDF")
    return FileResponse(abs_path, media_type="application/pdf", filename=filename)

@router.get("/declaration/primary.pdf")
async def download_primary_declaration(
    year: int,
    quarter: int | None = None,
    user: Account = Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    svc = TaxReportService(uow)
    summary = await svc.compute_summary(year=year, quarter=quarter)
    try:
        rel_key = await svc.export_tax_declaration_pdf(year=year, quarter=quarter, form_code=summary.primary_form)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    filename = summary.primary_form.replace("/", "_").replace("Đ", "D") + f"_{year}" + (f"_Q{quarter}" if quarter else "") + ".pdf"
    return await _send_tax_pdf(rel_key, filename)

@router.get("/declaration/01-tkn-cnkd.pdf")
async def download_01_tkn_cnkd(
    year: int,
    quarter: int | None = None,
    user: Account = Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    svc = TaxReportService(uow)
    try:
        rel_key = await svc.export_tax_declaration_pdf(year=year, quarter=quarter, form_code="01/TKN-CNKD")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    filename = f"01_TKN_CNKD_{year}" + (f"_Q{quarter}" if quarter else "") + ".pdf"
    return await _send_tax_pdf(rel_key, filename)

@router.get("/declaration/01-tts.pdf")
async def download_01_tts_legacy(
    year: int,
    quarter: int | None = None,
    user: Account = Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    return await download_primary_declaration(year=year, quarter=quarter, user=user, uow=uow)


@router.get("/revenue.csv")
async def download_revenue_csv(
    year: int,
    user: Account = Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    svc = TaxReportService(uow)
    data = await svc.export_revenue_csv(year=year)
    return Response(
        content=data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="doanh_thu_{year}.csv"'},
    )
