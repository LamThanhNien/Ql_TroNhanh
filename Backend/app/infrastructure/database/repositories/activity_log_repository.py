from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.activity_log import ActivityLog as ActivityLogEntity
from app.domain.repositories.activity_log_repository import IActivityLogRepository
from app.infrastructure.database.models.activity_log import ActivityLog as ActivityLogModel
from app.utils.tenant_context import get_tenant_scope


class SqlAlchemyActivityLogRepository(IActivityLogRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_entity(m: ActivityLogModel) -> ActivityLogEntity:
        return ActivityLogEntity(
            id=m.log_id,
            action=m.action,
            landlord_account_id=m.landlord_account_id,
            account_id=m.account_id,
            username=m.username,
            actor_role=m.actor_role,
            impersonated_landlord_id=m.impersonated_landlord_id,
            target_type=m.target_type,
            target_id=m.target_id,
            description=m.description,
            ip_address=m.ip_address,
            created_date=m.created_date,
        )

    async def add(self, log: ActivityLogEntity) -> ActivityLogEntity:
        # Auto-fill scope context if not explicitly provided.
        landlord_id = log.landlord_account_id
        actor_role = log.actor_role
        impersonated = log.impersonated_landlord_id
        if landlord_id is None or actor_role is None:
            scope = get_tenant_scope()
            if scope is not None:
                if landlord_id is None:
                    landlord_id = scope.landlord_account_id
                if actor_role is None:
                    actor_role = scope.role
                if impersonated is None and scope.is_impersonating:
                    impersonated = scope.landlord_account_id

        m = ActivityLogModel(
            action=log.action,
            landlord_account_id=landlord_id,
            account_id=log.account_id,
            username=log.username,
            actor_role=actor_role,
            impersonated_landlord_id=impersonated,
            target_type=log.target_type,
            target_id=log.target_id,
            description=log.description,
            ip_address=log.ip_address,
        )
        self._session.add(m)
        await self._session.flush()
        return self._to_entity(m)

    async def list(
        self,
        *,
        account_id: int | None = None,
        action: str | None = None,
        target_type: str | None = None,
        username_search: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        landlord_account_id: int | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[ActivityLogEntity], int]:
        stmt = select(ActivityLogModel)
        count_stmt = select(func.count()).select_from(ActivityLogModel)

        # Auto-scope unless caller explicitly passes a landlord filter (admin).
        if landlord_account_id is None:
            scope = get_tenant_scope()
            if scope and scope.landlord_account_id is not None:
                landlord_account_id = scope.landlord_account_id

        if landlord_account_id is not None:
            stmt = stmt.where(ActivityLogModel.landlord_account_id == landlord_account_id)
            count_stmt = count_stmt.where(ActivityLogModel.landlord_account_id == landlord_account_id)
        if account_id is not None:
            stmt = stmt.where(ActivityLogModel.account_id == account_id)
            count_stmt = count_stmt.where(ActivityLogModel.account_id == account_id)
        if action is not None:
            stmt = stmt.where(ActivityLogModel.action == action)
            count_stmt = count_stmt.where(ActivityLogModel.action == action)
        if target_type is not None:
            stmt = stmt.where(ActivityLogModel.target_type == target_type)
            count_stmt = count_stmt.where(ActivityLogModel.target_type == target_type)
        if username_search:
            pattern = f"%{username_search}%"
            stmt = stmt.where(ActivityLogModel.username.ilike(pattern))
            count_stmt = count_stmt.where(ActivityLogModel.username.ilike(pattern))
        if date_from is not None:
            stmt = stmt.where(ActivityLogModel.created_date >= date_from)
            count_stmt = count_stmt.where(ActivityLogModel.created_date >= date_from)
        if date_to is not None:
            upper = date_to + timedelta(days=1)
            stmt = stmt.where(ActivityLogModel.created_date < upper)
            count_stmt = count_stmt.where(ActivityLogModel.created_date < upper)

        stmt = stmt.order_by(ActivityLogModel.log_id.desc()).offset((page - 1) * page_size).limit(page_size)
        rows = (await self._session.execute(stmt)).scalars().all()
        total = (await self._session.execute(count_stmt)).scalar_one()
        return [self._to_entity(r) for r in rows], int(total)
