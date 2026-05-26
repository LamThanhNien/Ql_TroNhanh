"""Snapshot final IoT readings and unassign all active device mappings."""

from __future__ import annotations

import logging
from datetime import date

from app.application.commands.iot.auto_fill_readings import (
    AutoFillReadingsCommand,
    AutoFillReadingsHandler,
)
from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork

log = logging.getLogger(__name__)


class IotSnapshotAndUnassignService:
    def __init__(
        self,
        uow: IUnitOfWork,
        auto_fill_handler: AutoFillReadingsHandler,
        *,
        month: int | None = None,
        year: int | None = None,
    ):
        self.uow = uow
        self.auto_fill = auto_fill_handler
        today = date.today()
        self.month = month or today.month
        self.year = year or today.year

    async def snapshot_and_unassign_all(
        self,
        *,
        actor_id: int | None,
        actor_username: str | None,
        actor_ip: str | None,
    ) -> int:
        snapshot_ok = True
        try:
            await self.auto_fill.handle(AutoFillReadingsCommand(
                month=self.month, year=self.year,
                actor_id=actor_id, actor_username=actor_username, actor_ip=actor_ip,
            ))
        except Exception as exc:
            snapshot_ok = False
            log.warning("Snapshot before unassign failed: %s", exc)

        mappings = await self.uow.iot_device_maps.find_all_active()
        for m in mappings:
            m.is_active = False
            await self.uow.iot_device_maps.update(m)
            await AuditLogger(self.uow).log(
                action="IOT_AUTO_UNASSIGN",
                actor_id=actor_id, actor_username=actor_username, actor_ip=actor_ip,
                target_type="iot_device_map", target_id=m.id,
                description=(
                    f"Auto-unassign {m.device_id} "
                    f"(snapshot_ok={snapshot_ok})"
                ),
            )
        return len(mappings)
