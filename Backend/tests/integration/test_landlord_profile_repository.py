import pytest

from app.domain.entities.landlord_profile import LandlordProfile


@pytest.mark.asyncio
async def test_upsert_creates_singleton(uow):
    assert await uow.landlord_profile.get_singleton() is None
    saved = await uow.landlord_profile.upsert(
        LandlordProfile(id=None, full_name="A", phone="0900")
    )
    await uow.commit()
    assert saved.id is not None
    got = await uow.landlord_profile.get_singleton()
    assert got.full_name == "A"
    assert got.phone == "0900"


@pytest.mark.asyncio
async def test_upsert_updates_existing(uow):
    await uow.landlord_profile.upsert(LandlordProfile(id=None, full_name="A"))
    await uow.commit()
    await uow.landlord_profile.upsert(LandlordProfile(id=None, full_name="B"))
    await uow.commit()
    got = await uow.landlord_profile.get_singleton()
    assert got.full_name == "B"


@pytest.mark.asyncio
async def test_upsert_preserves_unmanaged_columns(uow, db):
    # Seed a row with columns the entity does NOT cover (house_address).
    from app.infrastructure.database.models.landlord_profile import LandlordProfile as LPModel
    m = LPModel(full_name="A", house_address="123 Main St")
    db.add(m)
    await db.flush()
    await uow.landlord_profile.upsert(LandlordProfile(id=None, full_name="B"))
    await uow.commit()
    # Re-fetch model directly
    from sqlalchemy import select
    row = (await db.execute(select(LPModel).limit(1))).scalar_one()
    assert row.full_name == "B"
    assert row.house_address == "123 Main St"  # must not be clobbered
