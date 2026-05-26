import pytest

from app.domain.entities.activity_log import ActivityLog


@pytest.mark.asyncio
async def test_add_and_list(uow):
    await uow.activity_logs.add(ActivityLog(
        id=None, account_id=1, action="LOGIN", target_type="account", target_id=1,
    ))
    await uow.activity_logs.add(ActivityLog(
        id=None, account_id=1, action="LOGOUT", target_type="account", target_id=1,
    ))
    await uow.commit()
    items, total = await uow.activity_logs.list(account_id=1)
    assert total == 2
    assert {i.action for i in items} == {"LOGIN", "LOGOUT"}


@pytest.mark.asyncio
async def test_list_filter_by_action(uow):
    await uow.activity_logs.add(ActivityLog(id=None, account_id=1, action="LOGIN"))
    await uow.activity_logs.add(ActivityLog(id=None, account_id=1, action="LOGOUT"))
    await uow.commit()
    items, total = await uow.activity_logs.list(action="LOGIN")
    assert total == 1
    assert items[0].action == "LOGIN"


@pytest.mark.asyncio
async def test_list_pagination(uow):
    for i in range(5):
        await uow.activity_logs.add(ActivityLog(id=None, action=f"ACTION_{i}"))
    await uow.commit()
    items_p1, total = await uow.activity_logs.list(page=1, page_size=2)
    assert total == 5
    assert len(items_p1) == 2
    items_p2, _ = await uow.activity_logs.list(page=2, page_size=2)
    assert len(items_p2) == 2
    # Orders by id desc; pages must not overlap
    ids_p1 = {i.id for i in items_p1}
    ids_p2 = {i.id for i in items_p2}
    assert ids_p1.isdisjoint(ids_p2)
