"""
Shared test fixtures for QuanLyTro backend tests.

Uses an in-memory SQLite database (StaticPool) so all sessions
in a single test share the same connection — no cross-session
visibility issues.
"""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import StaticPool
from httpx import AsyncClient, ASGITransport

# Import Base and all models so metadata is fully populated before create_all
from app.database import Base, get_db
from app.api.dependencies import get_uow
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.models import (  # noqa: F401  (registers all tables with Base)
    Account, Customer, Room, Contract, Bill, BillDetail,
    Service, Payment, Request, Notification, SoDienNuoc, SystemConfig,
    ContractSignatureModel, OTPVerificationModel, LandlordProfile, ActivityLog,
)
import app.infrastructure.database.models  # noqa: F401  (registers remaining tables: OnboardingSession, etc.)
from app.utils.security import hash_password, create_access_token

# ---------------------------------------------------------------------------
# Test database engine — single in-memory SQLite connection shared across all
# sessions in a test via StaticPool.
# ---------------------------------------------------------------------------
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


# ---------------------------------------------------------------------------
# Core fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """slowapi Limiter is module-level; reset storage between tests to avoid 429."""
    from app.api.routers.auth import limiter
    try:
        limiter.reset()
    except Exception:
        pass
    yield


@pytest_asyncio.fixture
async def db():
    """
    Provides a clean AsyncSession for each test.
    Tables are dropped and recreated before yielding so every test
    starts with an empty database.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def uow(db: AsyncSession):
    yield SqlAlchemyUnitOfWork(db)


@pytest_asyncio.fixture
async def client(db: AsyncSession):
    """
    HTTP test client that routes requests through the FastAPI app.

    Both `get_db` and `get_uow` are overridden so every request handler
    shares the same session as the test itself — data added with
    db.flush() in setup is immediately visible to handlers.
    """
    from app.main import app

    async def override_get_db():
        yield db

    async def override_get_uow():
        uow = SqlAlchemyUnitOfWork(db)
        yield uow

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_uow] = override_get_uow

    # ASGITransport does NOT send ASGI lifespan events, so the app's
    # startup hook (table creation / cron task) is never triggered.
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Account / token helper fixtures
# ---------------------------------------------------------------------------

@pytest_asyncio.fixture
async def admin_user(db: AsyncSession) -> Account:
    account = Account(
        username="admin",
        password=hash_password("Admin@123"),
        full_name="Admin User",
        role=0,   # Admin
        status=1,
    )
    db.add(account)
    await db.flush()
    return account


@pytest_asyncio.fixture
def admin_token(admin_user: Account) -> str:
    return create_access_token({
        "sub": str(admin_user.account_id),
        "username": admin_user.username,
        "role": admin_user.role,
    })


@pytest_asyncio.fixture
async def landlord_user(db: AsyncSession) -> Account:
    account = Account(
        username="landlord1",
        password=hash_password("Landlord@123"),
        full_name="Landlord One",
        role=1,   # Landlord
        status=1,
    )
    db.add(account)
    await db.flush()
    return account


@pytest_asyncio.fixture
def landlord_token(landlord_user: Account) -> str:
    return create_access_token({
        "sub": str(landlord_user.account_id),
        "username": landlord_user.username,
        "role": landlord_user.role,
    })


@pytest_asyncio.fixture
async def tenant_user(db: AsyncSession) -> Account:
    account = Account(
        username="tenant1",
        password=hash_password("Tenant@123"),
        full_name="Tenant One",
        role=2,   # Tenant
        status=1,
    )
    db.add(account)
    await db.flush()
    return account


@pytest_asyncio.fixture
def tenant_token(tenant_user: Account) -> str:
    return create_access_token({
        "sub": str(tenant_user.account_id),
        "username": tenant_user.username,
        "role": tenant_user.role,
    })
