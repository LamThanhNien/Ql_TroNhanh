"""Activity Logs router — admin only."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_uow, require_role
from app.application.queries.logs.get_logs import GetLogsHandler, GetLogsQuery
from app.application.unit_of_work import IUnitOfWork
from app.schemas.common import APIResponse, PaginationMeta

router = APIRouter(prefix="/logs", tags=["Activity Logs"])


def _parse_date(value: str | None, field_name: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} không hợp lệ, cần định dạng YYYY-MM-DD",
        )


@router.get("")
async def list_logs(
    page: int = 1,
    page_size: int = 20,
    action: str | None = None,
    target_type: str | None = None,
    username: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    _user=Depends(require_role(0)),
    uow: IUnitOfWork = Depends(get_uow),
):
    df = _parse_date(date_from, "date_from")
    dt = _parse_date(date_to, "date_to")
    logs, total = await GetLogsHandler(uow).handle(GetLogsQuery(
        action=action,
        target_type=target_type,
        username_search=username,
        date_from=df,
        date_to=dt,
        page=page, page_size=page_size,
    ))
    total_pages = (total + page_size - 1) // page_size if page_size else 0
    return APIResponse(
        data=[{
            "log_id": l.id,
            "account_id": l.account_id,
            "username": l.username,
            "action": l.action,
            "target_type": l.target_type,
            "target_id": l.target_id,
            "description": l.description,
            "ip_address": l.ip_address,
            "created_date": str(l.created_date) if l.created_date else None,
        } for l in logs],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=total, total_pages=total_pages),
    )
