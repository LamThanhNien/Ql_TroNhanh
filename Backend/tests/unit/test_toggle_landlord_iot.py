import pytest
from unittest.mock import AsyncMock, MagicMock

from app.application.commands.accounts.toggle_iot import (
    ToggleLandlordIotCommand,
    ToggleLandlordIotHandler,
)
from app.domain.entities.account import Account
from app.domain.exceptions import DomainError, NotFoundError


def _landlord(account_id: int = 5, iot_enabled: int = 0) -> Account:
    return Account(
        account_id=account_id, username="ll", password="p",
        full_name="Landlord", role=Account.ROLE_LANDLORD,
        iot_enabled=iot_enabled,
    )


def _fake_config(meter_mode: str = "MANUAL"):
    cfg = MagicMock()
    cfg.meter_mode = meter_mode
    return cfg


@pytest.mark.asyncio
async def test_toggle_off_to_on_no_side_effects():
    uow = MagicMock()
    uow.accounts.get = AsyncMock(return_value=_landlord(iot_enabled=0))
    uow.accounts.update = AsyncMock(side_effect=lambda a: a)
    uow.iot_device_maps.find_all_active = AsyncMock(return_value=[])
    cfg = _fake_config("MANUAL")
    uow.config.get_config = AsyncMock(return_value=cfg)
    uow.config.update = AsyncMock(side_effect=lambda c: c)
    uow.commit = AsyncMock()
    uow.activity_logs.add = AsyncMock()

    snapshot_service = MagicMock()
    snapshot_service.snapshot_and_unassign_all = AsyncMock()

    handler = ToggleLandlordIotHandler(uow, snapshot_service)
    result = await handler.handle(ToggleLandlordIotCommand(account_id=5, iot_enabled=1))

    assert result.iot_enabled == 1
    assert cfg.meter_mode == "IOT"
    snapshot_service.snapshot_and_unassign_all.assert_not_awaited()
    uow.commit.assert_awaited()


@pytest.mark.asyncio
async def test_toggle_on_to_off_triggers_snapshot_then_unassign():
    uow = MagicMock()
    uow.accounts.get = AsyncMock(return_value=_landlord(iot_enabled=1))
    uow.accounts.update = AsyncMock(side_effect=lambda a: a)
    cfg = _fake_config("IOT")
    uow.config.get_config = AsyncMock(return_value=cfg)
    uow.config.update = AsyncMock(side_effect=lambda c: c)
    uow.commit = AsyncMock()
    uow.activity_logs.add = AsyncMock()

    snapshot_service = MagicMock()
    snapshot_service.snapshot_and_unassign_all = AsyncMock()

    handler = ToggleLandlordIotHandler(uow, snapshot_service)
    result = await handler.handle(ToggleLandlordIotCommand(
        account_id=5, iot_enabled=0,
        actor_id=1, actor_username="admin",
    ))

    assert result.iot_enabled == 0
    assert cfg.meter_mode == "MANUAL"
    snapshot_service.snapshot_and_unassign_all.assert_awaited_once()
    uow.commit.assert_awaited()


@pytest.mark.asyncio
async def test_toggle_off_to_off_is_idempotent_no_snapshot():
    uow = MagicMock()
    uow.accounts.get = AsyncMock(return_value=_landlord(iot_enabled=0))
    uow.accounts.update = AsyncMock(side_effect=lambda a: a)
    cfg = _fake_config("MANUAL")
    uow.config.get_config = AsyncMock(return_value=cfg)
    uow.config.update = AsyncMock(side_effect=lambda c: c)
    uow.commit = AsyncMock()
    uow.activity_logs.add = AsyncMock()

    snapshot_service = MagicMock()
    snapshot_service.snapshot_and_unassign_all = AsyncMock()

    handler = ToggleLandlordIotHandler(uow, snapshot_service)
    await handler.handle(ToggleLandlordIotCommand(account_id=5, iot_enabled=0))

    snapshot_service.snapshot_and_unassign_all.assert_not_awaited()
    assert cfg.meter_mode == "MANUAL"


@pytest.mark.asyncio
async def test_toggle_rejects_non_landlord_role():
    admin = Account(
        account_id=1, username="admin", password="p",
        full_name="Admin", role=Account.ROLE_ADMIN,
    )
    uow = MagicMock()
    uow.accounts.get = AsyncMock(return_value=admin)

    handler = ToggleLandlordIotHandler(uow, MagicMock())

    with pytest.raises(DomainError):
        await handler.handle(ToggleLandlordIotCommand(account_id=1, iot_enabled=1))


@pytest.mark.asyncio
async def test_toggle_raises_not_found_when_account_missing():
    uow = MagicMock()
    uow.accounts.get = AsyncMock(return_value=None)

    handler = ToggleLandlordIotHandler(uow, MagicMock())

    with pytest.raises(NotFoundError):
        await handler.handle(ToggleLandlordIotCommand(account_id=999, iot_enabled=1))
