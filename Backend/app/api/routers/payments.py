"""Payments router — thin layer delegating to command/query handlers."""

import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_uow, require_role
from app.application.commands.payments.cancel_payment import CancelPaymentCommand, CancelPaymentHandler
from app.application.commands.payments.confirm_payment import ConfirmPaymentCommand, ConfirmPaymentHandler
from app.application.commands.payments.create_payment import CreatePaymentCommand, CreatePaymentHandler
from app.application.commands.payments.sepay_reconcile import (
    SePayReconcileCommand,
    SePayReconcileHandler,
)
from app.application.queries.payments.get_payments import (
    GetPaymentHandler, GetPaymentQuery, GetPaymentsHandler, GetPaymentsQuery,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import ConflictError, DomainError, NotFoundError
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.payment import PaymentCreate
from app.utils.error_messages import exception_to_user_message

router = APIRouter(prefix="/payments", tags=["Payments"])


def _payment_dict(p):
    return {
        "payment_id": p.payment_id, "bill_id": p.bill_id,
        "amount_paid": p.amount_paid, "payment_method": p.payment_method,
        "status": p.status, "transaction_ref": p.transaction_ref,
        "note": p.note,
        "created_date": str(p.created_date) if p.created_date else None,
    }


async def _ensure_tenant_can_access_payment(user: Account, uow: IUnitOfWork, payment_id: int) -> None:
    if user.role != Account.ROLE_TENANT:
        return

    payment = await uow.payments.get(payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Thanh toán không tồn tại")

    bill = await uow.bills.get(payment.bill_id)
    if not bill:
        raise HTTPException(status_code=404, detail="Hóa đơn không tồn tại")

    contract = await uow.contracts.get(bill.contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Hợp đồng không tồn tại")

    customer = await uow.customers.get(contract.customer_id)
    if not customer or customer.account_id != user.account_id:
        raise HTTPException(status_code=403, detail="Không có quyền truy cập thanh toán này")


@router.get("")
async def list_payments(
    page: int = 1, page_size: int = 20,
    bill_id: int | None = None, status: int | None = None,
    user=Depends(require_role(0, 1)), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetPaymentsHandler(uow).handle(GetPaymentsQuery(
        page=page, page_size=page_size, bill_id=bill_id, status=status,
    ))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[_payment_dict(p) for p in result.payments],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/{payment_id}")
async def get_payment(payment_id: int, user=Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    try:
        payment = await GetPaymentHandler(uow).handle(GetPaymentQuery(payment_id=payment_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Thanh toán không tồn tại")
    await _ensure_tenant_can_access_payment(user, uow, payment.payment_id)
    return APIResponse(data=_payment_dict(payment))


@router.post("")
async def create_payment(
    data: PaymentCreate, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        payment = await CreatePaymentHandler(uow).handle(CreatePaymentCommand(
            bill_id=data.bill_id, amount_paid=data.amount_paid,
            payment_method=data.payment_method, note=data.note,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, ConflictError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Tạo thanh toán thành công", data=_payment_dict(payment))


@router.patch("/{payment_id}/confirm")
async def confirm_payment(
    payment_id: int, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await ConfirmPaymentHandler(uow).handle(ConfirmPaymentCommand(
            payment_id=payment_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Xác nhận thanh toán thành công")


@router.patch("/{payment_id}/cancel")
async def cancel_payment(
    payment_id: int, user=Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await CancelPaymentHandler(uow).handle(CancelPaymentCommand(
            payment_id=payment_id,
            actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
        ))
    except (NotFoundError, DomainError) as e:
        raise HTTPException(status_code=400, detail=exception_to_user_message(e))
    return APIResponse(message="Hủy thanh toán thành công")


# ── SePay webhook ─────────────────────────────────────────────────────────────

class SePayWebhookBody(BaseModel):
    id: int | None = None
    gateway: str | None = None
    transactionDate: str | None = None
    accountNumber: str | None = None
    code: str | None = None
    content: str | None = None
    transferType: str | None = None
    transferAmount: float | None = None
    accumulated: float | None = None
    subAccount: str | None = None
    referenceCode: str | None = None
    description: str | None = None


def _extract_sepay_token(authorization: str | None) -> str | None:
    """SePay sends ``Authorization: Apikey <token>`` (also accepts ``Bearer <token>``)."""
    if not authorization:
        return None
    parts = authorization.strip().split(None, 1)
    if len(parts) != 2:
        return None
    scheme, value = parts[0].lower(), parts[1].strip()
    if scheme not in ("apikey", "bearer"):
        return None
    return value or None


@router.post("/sepay-webhook")
async def sepay_webhook(
    data: SePayWebhookBody,
    authorization: str | None = Header(default=None),
    uow: IUnitOfWork = Depends(get_uow),
):
    """SePay payment callback — auto-marks matching bill as paid.

    Authentication: requires ``Authorization: Apikey <token>`` matching
    ``system_config.sepay_webhook_token``. The webhook is rejected (401) if the
    token is missing, malformed, or does not match. If no token has been
    configured server-side, the webhook is rejected (503) — fail-closed so a
    misconfigured server cannot accept unauthenticated "payments".
    """
    cfg = await uow.config.get_config()
    expected = (cfg.sepay_webhook_token if cfg else None) or ""
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="SePay webhook chưa được cấu hình token; liên hệ quản trị viên",
        )

    provided = _extract_sepay_token(authorization)
    if not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Token webhook không hợp lệ")

    result = await SePayReconcileHandler(uow).handle(SePayReconcileCommand(
        transfer_type=data.transferType,
        content=data.content,
        transfer_amount=data.transferAmount,
        reference_code=data.referenceCode,
        transaction_id=data.id,
    ))
    return {"success": result.ok, "message": result.message}
