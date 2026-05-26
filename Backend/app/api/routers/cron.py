"""Cron endpoints for external schedulers (Dokploy, cron jobs, Cloud Scheduler).

Endpoints are authenticated via a shared static token in the `X-Cron-Token`
header that must match `settings.cron_token`. The token is checked with
``secrets.compare_digest`` to avoid timing attacks. When `cron_token` is empty,
all cron endpoints respond 503 — fail-closed so a forgotten config does not
silently allow unauthenticated mutations.

These endpoints are cross-tenant. They iterate every landlord's data, so they
bypass the normal tenant-scope guard via direct ``session.execute`` calls.
"""

from __future__ import annotations

import secrets
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select

from app.api.dependencies import get_uow
from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.config import get_settings
from app.domain.entities.contract import Contract as ContractEntity
from app.infrastructure.database.models.contract import Contract
from app.infrastructure.database.models.notification import Notification
from app.infrastructure.database.models.room import Room

router = APIRouter(prefix="/cron", tags=["Cron"])


def _check_token(token: str | None) -> None:
    settings = get_settings()
    expected = (settings.cron_token or "").strip()
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Cron endpoints chưa được cấu hình token (CRON_TOKEN env var)",
        )
    if not token or not secrets.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Token cron không hợp lệ")


def _add_months(d: date, months: int) -> date:
    if months <= 0:
        return d
    year = d.year + (d.month - 1 + months) // 12
    month = (d.month - 1 + months) % 12 + 1
    day = d.day
    while True:
        try:
            return d.replace(year=year, month=month, day=day)
        except ValueError:
            day -= 1
            if day < 1:
                raise


@router.post("/contracts")
async def cron_contracts(
    x_cron_token: str | None = Header(default=None, alias="X-Cron-Token"),
    uow: IUnitOfWork = Depends(get_uow),
):
    """Hourly/daily cron entrypoint for contract lifecycle housekeeping.

    Performs two passes per call (idempotent):

    1. **Auto-expire** Active contracts whose ``end_date + max_debt_months``
       has passed. Transitions status → Ended and releases the room if it was
       still marked Rented.

    2. **Auto-cancel stuck** Landlord-signed contracts whose tenant never
       countersigns within ``contract_sign_timeout_hours`` (default 24h).
       Notifies the landlord so they can re-issue.

    Returns counts so the cron driver can log them.
    """
    _check_token(x_cron_token)

    settings = get_settings()
    today = date.today()
    now = datetime.now(timezone.utc)
    timeout = timedelta(hours=settings.contract_sign_timeout_hours)
    sign_cutoff = now - timeout

    session = uow.accounts.session  # type: ignore[attr-defined]
    expired_ids: list[int] = []
    cancelled_ids: list[int] = []

    # ── 1. Auto-expire Active contracts past effective_end_date ────────────
    active_rows = (await session.execute(
        select(Contract).where(Contract.status == ContractEntity.STATUS_ACTIVE)
    )).scalars().all()
    for c in active_rows:
        effective = _add_months(c.end_date, int(c.max_debt_months or 0))
        if effective >= today:
            continue
        c.status = ContractEntity.STATUS_ENDED
        room = (await session.execute(
            select(Room).where(Room.room_id == c.room_id)
        )).scalars().first()
        if room and room.status == 1:  # Room.STATUS_RENTED
            room.status = 0  # Empty
        await AuditLogger(uow).log(
            action="CONTRACT_AUTO_EXPIRE",
            actor_id=None,
            actor_username="cron",
            actor_ip=None,
            target_type="contract",
            target_id=c.contract_id,
            description=(
                f"Tự động kết thúc HĐ #{c.contract_id} "
                f"(end_date={c.end_date}, grace={c.max_debt_months}m, effective={effective})"
            ),
        )
        expired_ids.append(c.contract_id)

    # ── 2. Auto-cancel Landlord-signed contracts whose tenant never signs ──
    stuck_rows = (await session.execute(
        select(Contract).where(
            Contract.status == ContractEntity.STATUS_LANDLORD_SIGNED,
            Contract.landlord_signed_at.isnot(None),
            Contract.landlord_signed_at < sign_cutoff,
        )
    )).scalars().all()
    for c in stuck_rows:
        c.status = ContractEntity.STATUS_CANCELLED
        # Notify landlord so they can re-issue.
        session.add(Notification(
            landlord_account_id=c.landlord_account_id,
            receiver_id=c.landlord_account_id,
            title="Hợp đồng bị huỷ do khách thuê không ký",
            content=(
                f"HĐ #{c.contract_id} đã bị huỷ tự động sau "
                f"{settings.contract_sign_timeout_hours} giờ không có chữ ký từ khách thuê."
            ),
            type=3,
            reference_id=c.contract_id,
        ))
        await AuditLogger(uow).log(
            action="CONTRACT_AUTO_CANCEL_TIMEOUT",
            actor_id=None,
            actor_username="cron",
            actor_ip=None,
            target_type="contract",
            target_id=c.contract_id,
            description=(
                f"HĐ #{c.contract_id} bị tự động huỷ sau "
                f"{settings.contract_sign_timeout_hours}h khách thuê không ký"
            ),
        )
        cancelled_ids.append(c.contract_id)

    await uow.commit()

    return {
        "success": True,
        "expired_count": len(expired_ids),
        "expired_ids": expired_ids,
        "cancelled_count": len(cancelled_ids),
        "cancelled_ids": cancelled_ids,
        "ran_at": now.isoformat(),
    }
