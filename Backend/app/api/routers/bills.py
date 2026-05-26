"""Bills router — thin layer delegating to command/query handlers."""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from urllib.parse import quote

from app.application.services.bill_export_service import BillExportService

from app.api.dependencies import AuditActor, get_audit_actor, get_mqtt_client, get_uow, require_role, get_current_user
from app.infrastructure.iot.mqtt_service_client import MqttServiceClient
from app.application.commands.bills.create_bill import CreateBillCommand, CreateBillHandler
from app.application.commands.bills.delete_bill import DeleteBillCommand, DeleteBillHandler
from app.application.commands.bills.generate_bills import GenerateBillsCommand, GenerateBillsHandler
from app.application.commands.bills.send_bill_notification import SendBillNotificationCommand, SendBillNotificationHandler
from app.application.commands.bills.sign_invoice import SignInvoiceCommand, SignInvoiceHandler
from app.application.commands.bills.update_bill import UpdateBillCommand, UpdateBillHandler
from app.application.queries.bills.get_invoice_xml import GetInvoiceXmlHandler, GetInvoiceXmlQuery
from app.application.queries.bills.verify_invoice_signature import (
    VerifyInvoiceSignatureHandler,
    VerifyInvoiceSignatureQuery,
)
from app.application.queries.bills.get_bill import GetBillHandler, GetBillQuery
from app.application.queries.bills.get_bill_details import GetBillDetailsHandler, GetBillDetailsQuery
from app.application.queries.bills.get_bills import GetBillsHandler, GetBillsQuery
from app.application.queries.bills.get_unpaid import GetUnpaidBillsHandler, GetUnpaidBillsQuery
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import ConflictError, DomainError, NotFoundError  # noqa: F401
from app.schemas.bill import BillCreate, BillGenerate, BillUpdate
from app.schemas.common import APIResponse, PaginationMeta
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/bills", tags=["Bills"])


def _bill_dict(b):
    return {
        "bill_id": b.bill_id, "contract_id": b.contract_id,
        "month": b.month, "year": b.year,
        "total_amount": b.total_amount,
        "subtotal_amount": getattr(b, "subtotal_amount", None),
        "vat_amount": getattr(b, "vat_amount", None),
        "due_date": str(b.due_date) if b.due_date else None,
        "paid": b.paid,
        "signature_status": getattr(b, "signature_status", 0),
        "invoice_no": getattr(b, "invoice_no", None),
        "invoice_symbol": getattr(b, "invoice_symbol", None),
        "signed_at": str(b.signed_at) if getattr(b, "signed_at", None) else None,
        "signer_cert_serial": getattr(b, "signer_cert_serial", None),
        "version": getattr(b, "version", 1),
        "created_date": str(b.created_date) if b.created_date else None,
        "details": [{
            "detail_id": d.detail_id, "type": d.type,
            "description": d.description, "quantity": d.quantity,
            "unit_price": d.unit_price, "amount": d.amount,
        } for d in (b.details or [])],
    }


async def _ensure_tenant_can_access_bill(user: Account, uow: IUnitOfWork, bill_id: int) -> None:
    if user.role != Account.ROLE_TENANT:
        return

    bill = await uow.bills.get(bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")

    contract = await uow.contracts.get(bill.contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Hợp đồng không tồn tại")

    customer = await uow.customers.get(contract.customer_id)
    if not customer or customer.account_id != user.account_id:
        raise HTTPException(status_code=403, detail="Không có quyền truy cập hóa đơn này")


@router.get("")
async def list_bills(
    page: int = 1, page_size: int = 20,
    month: int | None = None, year: int | None = None,
    paid: int | None = None, search: str | None = None,
    user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetBillsHandler(uow).handle(GetBillsQuery(
        page=page, page_size=page_size,
        month=month, year=year, status=paid, search=search,
    ))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[_bill_dict(b) for b in result.bills],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/unpaid")
async def get_unpaid(
    page: int = 1, page_size: int = 20,
    user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetUnpaidBillsHandler(uow).handle(GetUnpaidBillsQuery(page=page, page_size=page_size))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[_bill_dict(b) for b in result.bills],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/export-bulk")
async def export_bills_bulk(
    format: str = Query("pdf", regex="^(pdf|csv)$"),
    scope: str = Query(..., regex="^(month|quarter|year)$"),
    year: int = Query(...),
    month: int | None = Query(None, ge=1, le=12),
    quarter: int | None = Query(None, ge=1, le=4),
    user=Depends(require_role(0, 1)),
    uow: IUnitOfWork = Depends(get_uow),
):
    if scope == "month" and month is None:
        raise HTTPException(status_code=400, detail="month is required for scope=month")
    if scope == "quarter" and quarter is None:
        raise HTTPException(status_code=400, detail="quarter is required for scope=quarter")

    service = BillExportService(uow)
    suffix_parts = [scope, str(year)]
    if scope == "month":
        suffix_parts.append(f"{month:02d}")
    elif scope == "quarter":
        suffix_parts.append(f"Q{quarter}")
    suffix = "-".join(suffix_parts)

    if format == "csv":
        stream = await service.export_bulk_csv(scope, year, month, quarter)
        media_type = "text/csv; charset=utf-8"
        filename = f"hoa-don-{suffix}.csv"
    else:
        stream = await service.export_bulk_pdf(scope, year, month, quarter)
        media_type = "application/pdf"
        filename = f"hoa-don-{suffix}.pdf"

    headers = {
        "Content-Disposition": f"attachment; filename=\"{filename}\"; filename*=UTF-8''{quote(filename)}",
    }
    return StreamingResponse(stream, media_type=media_type, headers=headers)


@router.get("/{bill_id}")
async def get_bill(bill_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    try:
        bill = await GetBillHandler(uow).handle(GetBillQuery(bill_id=bill_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")
    await _ensure_tenant_can_access_bill(user, uow, bill.bill_id)
    return APIResponse(data=_bill_dict(bill))


@router.get("/{bill_id}/details")
async def get_bill_details(bill_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    try:
        result = await GetBillDetailsHandler(uow).handle(GetBillDetailsQuery(bill_id=bill_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")
    await _ensure_tenant_can_access_bill(user, uow, result.bill.bill_id)
    return APIResponse(data={
        **_bill_dict(result.bill),
        "payments": [{
            "payment_id": p.payment_id, "amount_paid": p.amount_paid,
            "payment_method": p.payment_method, "status": p.status,
            "created_date": str(p.created_date) if p.created_date else None,
        } for p in result.payments],
        "total_paid": result.total_paid,
    })


@router.post("/generate")
async def generate_bills(
    data: BillGenerate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
    mqtt: MqttServiceClient = Depends(get_mqtt_client),
):
    try:
        bills = await GenerateBillsHandler(uow, mqtt).handle(GenerateBillsCommand(
            month=data.month, year=data.year,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except DomainError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message=f"Đã tạo {len(bills)} hóa đơn", data=[_bill_dict(b) for b in bills])


@router.post("")
async def create_bill(
    data: BillCreate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        bill = await CreateBillHandler(uow).handle(CreateBillCommand(
            contract_id=data.contract_id, month=data.month, year=data.year,
            total_amount=data.total_amount, due_date=str(data.due_date) if data.due_date else None,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, ConflictError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Tạo hóa đơn thành công", data=_bill_dict(bill))


@router.put("/{bill_id}")
async def update_bill(
    bill_id: int, data: BillUpdate,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        updates = data.model_dump(exclude_unset=True)
        if "due_date" in updates and updates["due_date"] is not None:
            updates["due_date"] = str(updates["due_date"])
        bill = await UpdateBillHandler(uow).handle(UpdateBillCommand(
            bill_id=bill_id, **updates,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")
    except DomainError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Cập nhật hóa đơn thành công", data=_bill_dict(bill))


@router.delete("/{bill_id}")
async def delete_bill(
    bill_id: int, user=Depends(require_role(0)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await DeleteBillHandler(uow).handle(DeleteBillCommand(
            bill_id=bill_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")
    except DomainError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Xóa hóa đơn thành công")


@router.get("/{bill_id}/export")
async def export_bill(
    bill_id: int,
    format: str = Query("pdf", regex="^(pdf|csv)$"),
    user=Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await _ensure_tenant_can_access_bill(user, uow, bill_id)
        service = BillExportService(uow)
        if format == "csv":
            stream = await service.export_csv(bill_id)
            media_type = "text/csv; charset=utf-8"
            filename = f"hoa-don-{bill_id}.csv"
        else:
            stream = await service.export_pdf(bill_id)
            media_type = "application/pdf"
            filename = f"hoa-don-{bill_id}.pdf"
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")
    headers = {
        "Content-Disposition": f"attachment; filename=\"{filename}\"; filename*=UTF-8''{quote(filename)}",
    }
    return StreamingResponse(stream, media_type=media_type, headers=headers)


@router.post("/{bill_id}/sign")
async def sign_invoice(
    bill_id: int,
    user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        bill = await SignInvoiceHandler(uow).handle(SignInvoiceCommand(
            bill_id=bill_id,
            signer_id=user.account_id,
            actor_username=audit.actor_username,
            actor_ip=audit.actor_ip,
        ))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))
    except DomainError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Đã ký số hóa đơn", data=_bill_dict(bill))


@router.get("/{bill_id}/xml")
async def download_invoice_xml(
    bill_id: int,
    user=Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _ensure_tenant_can_access_bill(user, uow, bill_id)
    try:
        result = await GetInvoiceXmlHandler(uow).handle(GetInvoiceXmlQuery(bill_id=bill_id))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))
    except DomainError as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))

    suffix = f"{result.invoice_symbol or 'NO'}-{result.invoice_no or bill_id}.xml"
    headers = {
        "Content-Disposition": f"attachment; filename=\"hoa-don-{suffix}\"; "
                               f"filename*=UTF-8''{quote(f'hoa-don-{suffix}')}",
    }

    def _stream():
        yield result.xml

    return StreamingResponse(_stream(), media_type="application/xml; charset=utf-8", headers=headers)


@router.get("/{bill_id}/verify-signature")
async def verify_invoice_signature(
    bill_id: int,
    user=Depends(get_current_user),
    uow: IUnitOfWork = Depends(get_uow),
):
    await _ensure_tenant_can_access_bill(user, uow, bill_id)
    try:
        result = await VerifyInvoiceSignatureHandler(uow).handle(
            VerifyInvoiceSignatureQuery(bill_id=bill_id)
        )
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=exception_to_user_message(e))
    return APIResponse(data={
        "bill_id": result.bill_id,
        "has_xml": result.has_xml,
        "signature_valid": result.signature_valid,
        "stored_hash": result.stored_hash,
        "computed_hash": result.computed_hash,
        "hash_match": result.hash_match,
        "signer_cert_serial": result.signer_cert_serial,
        "signed_at": result.signed_at,
        "error": result.error,
    })


@router.post("/{bill_id}/send-notification")
async def send_notification(
    bill_id: int, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await SendBillNotificationHandler(uow).handle(SendBillNotificationCommand(
            bill_id=bill_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")
    return APIResponse(message="Đã gửi thông báo hóa đơn")
