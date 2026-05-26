"""AuditLogger — thin helper around activity_logs repository.

Each command handler that mutates state should call ``AuditLogger.log`` *before*
``uow.commit()``. The log entry then participates in the same transaction as the
business write, so a rollback drops the log too — no orphan log entries.
"""

from __future__ import annotations

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.activity_log import ActivityLog


class AuditLogger:
    def __init__(self, uow: IUnitOfWork) -> None:
        self.uow = uow

    async def log(
        self,
        *,
        action: str,
        actor_id: int | None,
        actor_username: str | None,
        actor_ip: str | None,
        target_type: str | None = None,
        target_id: int | None = None,
        description: str | None = None,
    ) -> None:
        await self.uow.activity_logs.add(ActivityLog(
            id=None,
            action=action,
            account_id=actor_id,
            username=actor_username,
            target_type=target_type,
            target_id=target_id,
            description=description,
            ip_address=actor_ip or "unknown",
        ))
