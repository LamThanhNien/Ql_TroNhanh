"""Notification commands + handlers."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.notification import Notification
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class CreateNotificationCommand:
    receiver_id: int
    title: str
    content: str
    type: int = 0
    sender_id: int | None = None
    reference_id: int | None = None
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class CreateNotificationHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: CreateNotificationCommand) -> Notification:
        receiver = await self.uow.accounts.get(cmd.receiver_id)
        if receiver is None:
            raise NotFoundError("Account", cmd.receiver_id)
        if receiver.status != 1:
            raise DomainError(
                f"Không thể gửi thông báo tới tài khoản đã khoá #{cmd.receiver_id}"
            )

        notif = Notification(
            notification_id=None,
            receiver_id=cmd.receiver_id,
            title=cmd.title,
            content=cmd.content,
            type=cmd.type,
            sender_id=cmd.sender_id,
            reference_id=cmd.reference_id,
        )
        saved = await self.uow.notifications.add(notif)
        await AuditLogger(self.uow).log(
            action="CREATE_NOTIFICATION",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="notification", target_id=saved.notification_id,
            description=f"Gửi thông báo '{cmd.title}' đến tài khoản #{cmd.receiver_id}",
        )
        await self.uow.commit()
        return saved


@dataclass
class MarkReadCommand:
    notification_id: int


class MarkReadHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: MarkReadCommand):
        notif = await self.uow.notifications.get(cmd.notification_id)
        if not notif:
            raise NotFoundError("Notification", cmd.notification_id)
        notif.mark_read()
        await self.uow.notifications.update(notif)
        await self.uow.commit()


@dataclass
class MarkAllReadCommand:
    receiver_id: int


class MarkAllReadHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: MarkAllReadCommand) -> int:
        count = await self.uow.notifications.mark_all_read(cmd.receiver_id)
        await self.uow.commit()
        return count


@dataclass
class BroadcastCommand:
    title: str
    content: str
    type: int = 0
    sender_id: int | None = None
    target: str = "all_tenants"
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class BroadcastHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: BroadcastCommand) -> int:
        filters = {"status": 1}
        if cmd.target == "all_tenants":
            filters["role"] = 2
        accounts, _ = await self.uow.accounts.list(filters=filters, page=1, page_size=10000)
        count = 0
        for account in accounts:
            notif = Notification(
                notification_id=None,
                receiver_id=account.account_id,
                title=cmd.title,
                content=cmd.content,
                type=cmd.type,
                sender_id=cmd.sender_id,
            )
            await self.uow.notifications.add(notif)
            count += 1
        await AuditLogger(self.uow).log(
            action="BROADCAST_NOTIFICATION",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="notification",
            description=f"Gửi thông báo broadcast '{cmd.title}' đến {count} tài khoản (target={cmd.target})",
        )
        await self.uow.commit()
        return count
