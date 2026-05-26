"""Round-trip test: iot_enabled persists through ORM model + repository."""

import pytest
from app.domain.entities.account import Account as AccountEntity


@pytest.mark.asyncio
async def test_iot_enabled_persists_round_trip(uow):
    """
    Verify that iot_enabled survives the full _to_model / _update_model /
    _to_entity cycle (i.e. the ORM column and all three repository hooks
    are wired up correctly).
    """
    # 1. Create a landlord account with default iot_enabled (=0)
    entity = AccountEntity(
        account_id=None,
        username="landlord_iot_test",
        password="hashed_pw",
        full_name="IoT Landlord",
        role=AccountEntity.ROLE_LANDLORD,
        status=AccountEntity.STATUS_ACTIVE,
        iot_enabled=0,
    )
    saved = await uow.accounts.add(entity)
    await uow.commit()

    account_id = saved.account_id
    assert account_id is not None, "add() must return a persisted entity with a PK"
    assert saved.iot_enabled == 0

    # 2. Flip to enabled, update, commit
    saved.enable_iot()
    assert saved.iot_enabled == 1
    await uow.accounts.update(saved)
    await uow.commit()

    # 3. Re-fetch and assert round-trip
    fetched = await uow.accounts.get(account_id)
    assert fetched is not None, "Account must be findable after commit"
    assert fetched.iot_enabled == 1, (
        f"Expected iot_enabled=1 after round-trip, got {fetched.iot_enabled}"
    )
