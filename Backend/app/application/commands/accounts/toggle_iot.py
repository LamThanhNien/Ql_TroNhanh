"""Toggle the IoT enable flag on a landlord account."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.account import Account
from app.domain.exceptions import DomainError, NotFoundError


@dataclass
class ToggleLandlordIotCommand:
    account_id: int
    iot_enabled: int  # 0 = OFF, 1 = ON
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class ToggleLandlordIotHandler:
    def __init__(self, uow: IUnitOfWork, snapshot_service):
        # snapshot_service exposes:
        #   async snapshot_and_unassign_all(actor_id, actor_username, actor_ip) -> int
        self.uow = uow
        self.snapshot_service = snapshot_service

    async def handle(self, cmd: ToggleLandlordIotCommand) -> Account:
        account = await self.uow.accounts.get(cmd.account_id)
        if not account:
            raise NotFoundError("Account", cmd.account_id)
        if account.role != Account.ROLE_LANDLORD:
            raise DomainError("IoT toggle chỉ áp dụng cho tài khoản chủ trọ")

        previous = account.iot_enabled
        new_value = 1 if cmd.iot_enabled == 1 else 0

        if new_value == 1:
            account.enable_iot()
        else:
            account.disable_iot()
        saved = await self.uow.accounts.update(account)

        unassigned_count = 0
        if previous == 1 and new_value == 0:
            unassigned_count = await self.snapshot_service.snapshot_and_unassign_all(
                actor_id=cmd.actor_id,
                actor_username=cmd.actor_username,
                actor_ip=cmd.actor_ip,
            )

        # Couple per-landlord flag with the global meter_mode config so the
        # utilities page reflects the toggle without a second admin action.
        config = await self.uow.config.get_config()
        if config is not None:
            config.meter_mode = "IOT" if new_value == 1 else "MANUAL"
            await self.uow.config.update(config)

        await AuditLogger(self.uow).log(
            action="TOGGLE_LANDLORD_IOT",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="account", target_id=saved.account_id,
            description=(
                f"IoT {'BẬT' if new_value == 1 else 'TẮT'} cho landlord "
                f"'{saved.username}' (unassigned={unassigned_count}, "
                f"meter_mode={'IOT' if new_value == 1 else 'MANUAL'})"
            ),
        )
        await self.uow.commit()
        return saved
