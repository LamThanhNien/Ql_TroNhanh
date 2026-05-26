"""Public payment lookup router for anonymous bill search by phone number."""

import re
import time
from collections import deque
from threading import Lock

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request

from app.api.dependencies import get_uow
from app.api.routers.auth import limiter
from app.application.unit_of_work import IUnitOfWork
from app.domain.repositories.bill_repository import PublicBillDetail
from app.schemas.common import APIResponse
from app.schemas.public_payment import PublicPaymentLookupRequest
from app.utils.vietqr import build_vietqr_url, make_payment_content

router = APIRouter(prefix="/public-payments", tags=["Public Payments"])


class _PhoneSearchThrottle:
    """In-memory sliding-window throttle for /public-payments/search keyed by
    normalized phone number. Blocks bulk enumeration that bypasses per-IP limit
    via proxy rotation."""

    def __init__(self, max_calls: int, window_sec: int) -> None:
        self.max_calls = max_calls
        self.window_sec = window_sec
        self._calls: dict[str, deque[float]] = {}
        self._lock = Lock()

    def hit(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_sec
        with self._lock:
            dq = self._calls.setdefault(key, deque())
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= self.max_calls:
                return False
            dq.append(now)
            # Opportunistic cleanup to bound memory.
            if len(self._calls) > 4096:
                stale = [k for k, v in self._calls.items() if not v]
                for k in stale[:1000]:
                    self._calls.pop(k, None)
            return True


_phone_search_throttle = _PhoneSearchThrottle(max_calls=5, window_sec=60)


def _canonical_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("84") and len(digits) >= 11:
        return f"0{digits[2:]}"
    if digits.startswith("0"):
        return digits
    if len(digits) == 9:
        return f"0{digits}"
    return digits


def _phone_candidates(phone: str) -> tuple[str, list[str]]:
    canonical = _canonical_phone(phone)
    if len(canonical) < 10:
        raise HTTPException(status_code=400, detail="Số điện thoại không hợp lệ")
    candidates = {canonical}
    if canonical.startswith("0"):
        international = f"84{canonical[1:]}"
        candidates.add(international)
        candidates.add(f"+{international}")
    return canonical, list(candidates)


def _serialize_detail(d: PublicBillDetail) -> dict:
    return {
        "bill_id": d.bill_id,
        "contract_id": d.contract_id,
        "month": d.month,
        "year": d.year,
        "total_amount": d.total_amount,
        "due_date": str(d.due_date) if d.due_date else None,
        "paid": d.paid,
        "customer": {
            "customer_id": d.customer_id,
            "full_name": d.customer_name,
            "phone": d.customer_phone,
        },
        "room": {
            "room_id": d.room_id,
            "room_number": d.room_number,
        },
        "details": d.details,
        "payments": d.payments,
    }


@router.post("/search")
@limiter.limit("15/minute")
async def search_public_bills(
    request: Request,
    payload: PublicPaymentLookupRequest = Body(...),
    uow: IUnitOfWork = Depends(get_uow),
):
    canonical, candidates = _phone_candidates(payload.phone)
    if not _phone_search_throttle.hit(canonical):
        raise HTTPException(
            status_code=429,
            detail="Quá nhiều lượt tra cứu cho số điện thoại này. Vui lòng thử lại sau ít phút.",
        )
    summaries = await uow.bills.search_unpaid_by_phones(candidates)
    bills = [
        {
            "bill_id": s.bill_id,
            "contract_id": s.contract_id,
            "month": s.month,
            "year": s.year,
            "total_amount": s.total_amount,
            "due_date": str(s.due_date) if s.due_date else None,
            "paid": s.paid,
            "customer_id": s.customer_id,
            "customer_name": s.customer_name,
            "room_id": s.room_id,
            "room_number": s.room_number,
            "contract_status": s.contract_status,
        }
        for s in summaries
    ]
    return APIResponse(data={
        "phone": canonical,
        "total_unpaid_bills": len(bills),
        "total_unpaid_amount": sum(b["total_amount"] for b in bills),
        "bills": bills,
    })


@router.get("/bills/{bill_id}")
@limiter.limit("30/minute")
async def get_public_bill_detail(
    request: Request,
    bill_id: int,
    phone: str = Query(..., min_length=8, max_length=30),
    uow: IUnitOfWork = Depends(get_uow),
):
    _, candidates = _phone_candidates(phone)
    detail = await uow.bills.get_with_details_by_phones(bill_id, candidates)
    if not detail:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy hóa đơn phù hợp với số điện thoại này",
        )
    return APIResponse(data=_serialize_detail(detail))


@router.get("/bills/{bill_id}/payment-qr")
@limiter.limit("30/minute")
async def get_public_bill_payment_qr(
    request: Request,
    bill_id: int,
    phone: str = Query(..., min_length=8, max_length=30),
    uow: IUnitOfWork = Depends(get_uow),
):
    _, candidates = _phone_candidates(phone)
    detail = await uow.bills.get_with_details_by_phones(bill_id, candidates)
    if not detail:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy hóa đơn phù hợp với số điện thoại này",
        )
    if detail.paid:
        return APIResponse(data={"paid": True, "qr_url": None, "payment_content": None})

    cfg = await uow.config.get_config()
    if not cfg or not cfg.bank_short_code or not cfg.bank_account_number:
        return APIResponse(data={
            "paid": False,
            "qr_url": None,
            "payment_content": None,
            "message": "Chưa cấu hình thông tin ngân hàng",
        })

    payment_content = make_payment_content(
        detail.room_number or str(detail.contract_id),
        detail.month,
        detail.year,
    )
    qr_url = build_vietqr_url(
        bank_short_code=cfg.bank_short_code,
        account_number=cfg.bank_account_number,
        account_name=cfg.bank_account_name or "",
        amount=int(detail.total_amount),
        add_info=payment_content,
    )
    if not qr_url:
        return APIResponse(data={
            "paid": False,
            "qr_url": None,
            "payment_content": payment_content,
            "message": "Không thể tạo mã QR cho ngân hàng đã cấu hình",
        })
    return APIResponse(data={
        "paid": False,
        "qr_url": qr_url,
        "payment_content": payment_content,
        "amount": int(detail.total_amount),
        "bank_short_code": cfg.bank_short_code,
        "bank_account_number": cfg.bank_account_number,
        "bank_account_name": cfg.bank_account_name,
    })
