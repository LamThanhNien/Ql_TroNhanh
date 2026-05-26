"""Notifications router — thin layer delegating to command/query handlers."""

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import AuditActor, get_audit_actor, get_current_user, get_uow, require_role
from app.application.commands.notifications.crud import (
    BroadcastCommand, BroadcastHandler,
    CreateNotificationCommand, CreateNotificationHandler,
    MarkAllReadCommand, MarkAllReadHandler,
    MarkReadCommand, MarkReadHandler,
)
from app.application.queries.notifications.get_notifications import (
    GetNotificationsHandler, GetNotificationsQuery,
    GetUnreadCountHandler, GetUnreadCountQuery,
)
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import NotFoundError
from app.schemas.common import APIResponse, PaginationMeta
from app.schemas.notification import NotificationCreate, NotificationBroadcast

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _notif_dict(n):
    return {
        "notification_id": n.notification_id, "receiver_id": n.receiver_id,
        "title": n.title, "content": n.content,
        "type": n.type, "is_read": n.is_read,
        "sender_id": n.sender_id, "reference_id": n.reference_id,
        "created_date": str(n.created_date) if n.created_date else None,
    }


@router.get("")
async def list_notifications(
    page: int = 1, page_size: int = 20, include_sent: bool = False,
    user: Account = Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow),
):
    result = await GetNotificationsHandler(uow).handle(GetNotificationsQuery(
        page=page, page_size=page_size, receiver_id=user.account_id,
        sender_id=user.account_id if include_sent else None,
    ))
    total_pages = (result.total + page_size - 1) // page_size
    return APIResponse(
        data=[_notif_dict(n) for n in result.notifications],
        pagination=PaginationMeta(page=page, page_size=page_size, total_items=result.total, total_pages=total_pages),
    )


@router.get("/unread-count")
async def unread_count(user: Account = Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    count = await GetUnreadCountHandler(uow).handle(GetUnreadCountQuery(receiver_id=user.account_id))
    return APIResponse(data={"unread_count": count})


@router.post("")
async def create_notification(
    data: NotificationCreate,
    user: Account = Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    notif = await CreateNotificationHandler(uow).handle(CreateNotificationCommand(
        receiver_id=data.receiver_id, title=data.title, content=data.content,
        type=data.type, sender_id=user.account_id,
        actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
    ))
    return APIResponse(message="Gửi thông báo thành công", data=_notif_dict(notif))


@router.post("/broadcast")
async def broadcast(
    data: NotificationBroadcast,
    user: Account = Depends(require_role(0, 1)),
    audit: AuditActor = Depends(get_audit_actor),
    uow: IUnitOfWork = Depends(get_uow),
):
    result = await BroadcastHandler(uow).handle(BroadcastCommand(
        title=data.title, content=data.content, type=data.type,
        target=data.target, sender_id=user.account_id,
        actor_id=audit.actor_id, actor_username=audit.actor_username, actor_ip=audit.actor_ip,
    ))
    return APIResponse(message=f"Đã gửi {result} thông báo")


@router.patch("/{notification_id}/read")
async def mark_read(
    notification_id: int,
    user: Account = Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow),
):
    try:
        await MarkReadHandler(uow).handle(MarkReadCommand(notification_id=notification_id))
    except NotFoundError:
        raise HTTPException(status_code=404, detail="Thông báo không tồn tại")
    return APIResponse(message="Đã đánh dấu đã đọc")


@router.patch("/read-all")
async def mark_all_read(user: Account = Depends(get_current_user), uow: IUnitOfWork = Depends(get_uow)):
    count = await MarkAllReadHandler(uow).handle(MarkAllReadCommand(receiver_id=user.account_id))
    return APIResponse(message=f"Đã đánh dấu {count} thông báo đã đọc")
