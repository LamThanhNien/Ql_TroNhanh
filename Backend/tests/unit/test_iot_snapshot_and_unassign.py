import pytest
from unittest.mock import AsyncMock, MagicMock

from app.application.services.iot_snapshot_and_unassign import (
    IotSnapshotAndUnassignService,
)


class _Mapping:
    def __init__(self, mid, device_id):
        self.id = mid
        self.device_id = device_id
        self.is_active = True


@pytest.mark.asyncio
async def test_runs_auto_fill_then_deactivates_each_mapping():
    uow = MagicMock()
    mappings = [_Mapping(1, "esp32-A"), _Mapping(2, "esp32-B")]
    uow.iot_device_maps.find_all_active = AsyncMock(return_value=mappings)
    uow.iot_device_maps.update = AsyncMock()
    uow.activity_logs.add = AsyncMock()

    auto_fill = MagicMock()
    auto_fill.handle = AsyncMock(return_value=[])

    service = IotSnapshotAndUnassignService(uow, auto_fill, month=5, year=2026)
    count = await service.snapshot_and_unassign_all(
        actor_id=1, actor_username="admin", actor_ip="127.0.0.1",
    )

    assert count == 2
    auto_fill.handle.assert_awaited_once()
    assert uow.iot_device_maps.update.await_count == 2
    for m in mappings:
        assert m.is_active is False


@pytest.mark.asyncio
async def test_handles_zero_active_mappings():
    uow = MagicMock()
    uow.iot_device_maps.find_all_active = AsyncMock(return_value=[])
    uow.activity_logs.add = AsyncMock()
    auto_fill = MagicMock()
    auto_fill.handle = AsyncMock(return_value=[])

    service = IotSnapshotAndUnassignService(uow, auto_fill, month=5, year=2026)
    count = await service.snapshot_and_unassign_all(
        actor_id=1, actor_username="admin", actor_ip=None,
    )
    assert count == 0


@pytest.mark.asyncio
async def test_continues_unassign_even_if_auto_fill_raises():
    uow = MagicMock()
    mappings = [_Mapping(1, "esp32-A")]
    uow.iot_device_maps.find_all_active = AsyncMock(return_value=mappings)
    uow.iot_device_maps.update = AsyncMock()
    uow.activity_logs.add = AsyncMock()

    auto_fill = MagicMock()
    auto_fill.handle = AsyncMock(side_effect=RuntimeError("mqtt offline"))

    service = IotSnapshotAndUnassignService(uow, auto_fill, month=5, year=2026)
    count = await service.snapshot_and_unassign_all(
        actor_id=1, actor_username="admin", actor_ip=None,
    )

    assert count == 1
    assert mappings[0].is_active is False
