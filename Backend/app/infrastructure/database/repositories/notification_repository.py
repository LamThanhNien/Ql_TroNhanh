"""SQLAlchemy implementation of INotificationRepository — tenant-scoped.

For notifications, the natural primary filter is the receiver (recipient gets
their own messages). We additionally scope by landlord so an admin acting on
behalf of landlord A cannot receive a notification owned by landlord B.
"""

from __future__ import annotations

from sqlalchemy import or_, select, update, func as sa_func

from app.domain.entities.notification import Notification as NotifEntity
from app.domain.repositories.notification_repository import INotificationRepository
from app.infrastructure.database.models.notification import Notification
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)


class SqlAlchemyNotificationRepository(
    TenantScopedSqlAlchemyRepository[NotifEntity], INotificationRepository
):
    model_class = Notification
    pk_field = "notification_id"

    def _to_entity(self, model: Notification) -> NotifEntity:
        return NotifEntity(
            notification_id=model.notification_id,
            landlord_account_id=model.landlord_account_id,
            receiver_id=model.receiver_id,
            title=model.title,
            content=model.content,
            type=model.type,
            sender_id=model.sender_id,
            reference_id=model.reference_id,
            is_read=model.is_read,
            created_date=model.created_date,
        )

    def _to_model(self, entity: NotifEntity) -> Notification:
        return Notification(
            landlord_account_id=entity.landlord_account_id or self._resolve_landlord_id_for_write(),
            receiver_id=entity.receiver_id,
            title=entity.title,
            content=entity.content,
            type=entity.type,
            sender_id=entity.sender_id,
            reference_id=entity.reference_id,
            is_read=entity.is_read,
        )

    def _update_model(self, model: Notification, entity: NotifEntity):
        model.is_read = entity.is_read

    async def find_unread_count(self, receiver_id: int) -> int:
        stmt = select(sa_func.count()).select_from(Notification).where(
            Notification.receiver_id == receiver_id,
            Notification.is_read == False,  # noqa: E712
        )
        stmt = self._apply_optional_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def list_by_user(
        self,
        receiver_id: int,
        sender_id: int | None = None,
        is_read: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[NotifEntity], int]:
        if sender_id is not None:
            base_cond = or_(
                Notification.receiver_id == receiver_id,
                Notification.sender_id == sender_id,
            )
        else:
            base_cond = Notification.receiver_id == receiver_id

        stmt = select(Notification).where(base_cond)
        count_stmt = select(sa_func.count()).select_from(Notification).where(base_cond)
        stmt = self._apply_optional_tenant_filter(stmt)
        count_stmt = self._apply_optional_tenant_filter(count_stmt)

        if is_read is not None:
            stmt = stmt.where(Notification.is_read == is_read)
            count_stmt = count_stmt.where(Notification.is_read == is_read)

        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar() or 0

        stmt = stmt.order_by(Notification.created_date.desc())
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        return [self._to_entity(m) for m in models], total

    async def mark_all_read(self, receiver_id: int) -> int:
        stmt = (
            update(Notification)
            .where(
                Notification.receiver_id == receiver_id,
                Notification.is_read == False,  # noqa: E712
            )
            .values(is_read=True)
        )
        stmt = self._apply_optional_tenant_filter(stmt)
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount
