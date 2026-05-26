"""Unit tests for TenantScopedSqlAlchemyRepository — filter + write guard.

Uses in-memory SQLite to verify the filter behavior without touching real models.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy import Column, Integer, String
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import declarative_base

from app.domain.exceptions import DomainError
from app.domain.value_objects.tenant_scope import (
    ROLE_ADMIN,
    ROLE_LANDLORD,
    TenantScope,
)
from app.infrastructure.database.repositories.tenant_scoped_base import (
    TenantScopedSqlAlchemyRepository,
)
from app.utils.tenant_context import tenant_scope_ctx


Base = declarative_base()


class WidgetModel(Base):
    __tablename__ = "widgets"
    widget_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    landlord_account_id = Column(Integer, nullable=False)


class WidgetEntity:
    def __init__(self, widget_id, name, landlord_account_id):
        self.widget_id = widget_id
        self.name = name
        self.landlord_account_id = landlord_account_id


class WidgetRepo(TenantScopedSqlAlchemyRepository[WidgetEntity]):
    model_class = WidgetModel
    pk_field = "widget_id"

    def _to_entity(self, model: WidgetModel) -> WidgetEntity:
        return WidgetEntity(
            widget_id=model.widget_id,
            name=model.name,
            landlord_account_id=model.landlord_account_id,
        )

    def _to_model(self, entity: WidgetEntity) -> WidgetModel:
        return WidgetModel(
            name=entity.name,
            landlord_account_id=self._resolve_landlord_id_for_write(),
        )

    def _update_model(self, model: WidgetModel, entity: WidgetEntity) -> None:
        model.name = entity.name


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_sm = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_sm() as s:
        yield s
    await engine.dispose()


@pytest_asyncio.fixture
async def seeded_session(session):
    session.add_all([
        WidgetModel(name="A1", landlord_account_id=10),
        WidgetModel(name="A2", landlord_account_id=10),
        WidgetModel(name="B1", landlord_account_id=20),
    ])
    await session.commit()
    yield session


@pytest.mark.asyncio
async def test_landlord_sees_only_own(seeded_session):
    repo = WidgetRepo(seeded_session)
    scope = TenantScope(actor_account_id=10, role=ROLE_LANDLORD, landlord_account_id=10)
    with tenant_scope_ctx(scope):
        items, total = await repo.list()
    assert total == 2
    assert {w.name for w in items} == {"A1", "A2"}


@pytest.mark.asyncio
async def test_landlord_cannot_read_other(seeded_session):
    repo = WidgetRepo(seeded_session)
    scope = TenantScope(actor_account_id=20, role=ROLE_LANDLORD, landlord_account_id=20)
    with tenant_scope_ctx(scope):
        b1 = await repo.get(1)
    assert b1 is None


@pytest.mark.asyncio
async def test_admin_no_scope_reads_all(seeded_session):
    repo = WidgetRepo(seeded_session)
    scope = TenantScope(actor_account_id=1, role=ROLE_ADMIN, landlord_account_id=None)
    with tenant_scope_ctx(scope):
        items, total = await repo.list()
    assert total == 3


@pytest.mark.asyncio
async def test_admin_no_scope_cannot_write(seeded_session):
    repo = WidgetRepo(seeded_session)
    scope = TenantScope(actor_account_id=1, role=ROLE_ADMIN, landlord_account_id=None)
    with tenant_scope_ctx(scope):
        with pytest.raises(DomainError, match="cannot mutate"):
            await repo.add(WidgetEntity(widget_id=None, name="X", landlord_account_id=None))


@pytest.mark.asyncio
async def test_admin_impersonating_can_write(seeded_session):
    repo = WidgetRepo(seeded_session)
    scope = TenantScope(
        actor_account_id=1,
        role=ROLE_ADMIN,
        landlord_account_id=10,
        is_impersonating=True,
        impersonate_session_id="s1",
    )
    with tenant_scope_ctx(scope):
        created = await repo.add(WidgetEntity(widget_id=None, name="Imp", landlord_account_id=None))
    assert created.landlord_account_id == 10


@pytest.mark.asyncio
async def test_no_scope_raises(session):
    repo = WidgetRepo(session)
    with pytest.raises(RuntimeError):
        await repo.list()


@pytest.mark.asyncio
async def test_landlord_cannot_update_other_landlord_data(seeded_session):
    repo = WidgetRepo(seeded_session)
    scope = TenantScope(actor_account_id=20, role=ROLE_LANDLORD, landlord_account_id=20)
    other_widget = WidgetEntity(widget_id=1, name="hijack", landlord_account_id=10)
    with tenant_scope_ctx(scope):
        with pytest.raises(ValueError, match="not found"):
            await repo.update(other_widget)
