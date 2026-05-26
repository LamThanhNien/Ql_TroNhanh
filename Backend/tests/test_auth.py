"""
Integration tests for /api/v1/auth/* endpoints.

Uses the shared `client` and `db` fixtures from conftest.py.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import Account
from app.utils.security import create_refresh_token, hash_password


# ---------------------------------------------------------------------------
# POST /api/v1/auth/register
# ---------------------------------------------------------------------------

class TestRegisterDisabled:
    async def test_register_is_disabled(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "password": "pass1234",
            "full_name": "New User",
        })
        # 404 — endpoint deliberately hides itself rather than advertising
        # 403, which would confirm to scrapers that registration exists.
        assert response.status_code == 404
        assert "vô hiệu" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# Bootstrap super admin helper
# ---------------------------------------------------------------------------

class TestBootstrapSuperAdmin:
    async def test_creates_bootstrap_admin_when_missing(self, db: AsyncSession):
        from app.application.services.bootstrap_admin import ensure_bootstrap_admin_exists
        from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork

        uow = SqlAlchemyUnitOfWork(db)
        created = await ensure_bootstrap_admin_exists(uow)
        assert created is True

        result = await db.execute(select(Account).where(Account.role == 0))
        admin = result.scalar_one()
        assert admin.username == "admin"
        assert admin.must_change_password == 1

    async def test_does_not_duplicate_bootstrap_admin(self, db: AsyncSession):
        from app.application.services.bootstrap_admin import ensure_bootstrap_admin_exists
        from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork

        db.add(Account(
            username="existing_admin",
            password=hash_password("safe_password"),
            full_name="Existing Admin",
            role=0,
            status=1,
            must_change_password=0,
        ))
        await db.flush()

        uow = SqlAlchemyUnitOfWork(db)
        created = await ensure_bootstrap_admin_exists(uow)
        assert created is False

        result = await db.execute(select(Account).where(Account.role == 0))
        admins = result.scalars().all()
        assert len(admins) == 1
        assert admins[0].username == "existing_admin"


# ---------------------------------------------------------------------------
# POST /api/v1/auth/login
# ---------------------------------------------------------------------------

class TestLogin:
    async def test_login_success(self, client: AsyncClient, db: AsyncSession):
        db.add(Account(
            username="loginuser",
            password=hash_password("correct_pass"),
            full_name="Login User",
            role=1,
            status=1,
        ))
        await db.flush()

        response = await client.post("/api/v1/auth/login", json={
            "username": "loginuser",
            "password": "correct_pass",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["token_type"] == "bearer"
        assert data["data"]["user"]["username"] == "loginuser"

    async def test_login_wrong_password(self, client: AsyncClient, db: AsyncSession):
        db.add(Account(
            username="loginuser2",
            password=hash_password("correct_pass"),
            full_name="Login User 2",
            role=1,
            status=1,
        ))
        await db.flush()

        response = await client.post("/api/v1/auth/login", json={
            "username": "loginuser2",
            "password": "wrong_pass",
        })
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/login", json={
            "username": "ghost",
            "password": "anypass",
        })
        assert response.status_code == 401

    async def test_login_locked_account(self, client: AsyncClient, db: AsyncSession):
        db.add(Account(
            username="locked_user",
            password=hash_password("pass123"),
            full_name="Locked",
            role=1,
            status=0,
        ))
        await db.flush()

        response = await client.post("/api/v1/auth/login", json={
            "username": "locked_user",
            "password": "pass123",
        })
        assert response.status_code == 403

    async def test_login_returns_access_token_and_sets_refresh_cookie(self, client: AsyncClient, db: AsyncSession):
        db.add(Account(
            username="tokenuser",
            password=hash_password("pass123"),
            full_name="Token User",
            role=1,
            status=1,
        ))
        await db.flush()

        response = await client.post("/api/v1/auth/login", json={
            "username": "tokenuser",
            "password": "pass123",
        })
        data = response.json()["data"]
        assert "access_token" in data
        assert "refresh_token" not in data
        assert "refresh_token=" in response.headers.get("set-cookie", "")
        assert "expires_in" in data

    async def test_login_returns_must_change_password_flag(self, client: AsyncClient, db: AsyncSession):
        db.add(Account(
            username="bootstrap_admin",
            password=hash_password("admin"),
            full_name="Bootstrap Admin",
            role=0,
            status=1,
            must_change_password=1,
        ))
        await db.flush()

        response = await client.post("/api/v1/auth/login", json={
            "username": "bootstrap_admin",
            "password": "admin",
        })
        assert response.status_code == 200
        assert response.json()["data"]["user"]["must_change_password"] == 1


# ---------------------------------------------------------------------------
# POST /api/v1/auth/token (Swagger OAuth2)
# ---------------------------------------------------------------------------

class TestSwaggerOAuthToken:
    async def test_token_success_with_oauth2_form(self, client: AsyncClient, db: AsyncSession):
        db.add(Account(
            username="swaggeruser",
            password=hash_password("swagger_pass"),
            full_name="Swagger User",
            role=1,
            status=1,
        ))
        await db.flush()

        response = await client.post("/api/v1/auth/token", data={
            "username": "swaggeruser",
            "password": "swagger_pass",
        })

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "success" not in data

    async def test_openapi_uses_swagger_token_endpoint(self, client: AsyncClient):
        response = await client.get("/openapi.json")

        assert response.status_code == 200
        schema = response.json()
        security_scheme = schema["components"]["securitySchemes"]["OAuth2PasswordBearer"]
        assert security_scheme["flows"]["password"]["tokenUrl"] == "/api/v1/auth/token"


# ---------------------------------------------------------------------------
# POST /api/v1/auth/refresh
# ---------------------------------------------------------------------------

class TestRefreshToken:
    async def test_refresh_success(self, client: AsyncClient, db: AsyncSession):
        account = Account(
            username="refreshuser",
            password=hash_password("pass"),
            full_name="Refresh User",
            role=1,
            status=1,
        )
        db.add(account)
        await db.flush()

        refresh_token = create_refresh_token({
            "sub": str(account.account_id),
            "username": account.username,
            "role": account.role,
        })
        client.cookies.set("refresh_token", refresh_token)

        response = await client.post("/api/v1/auth/refresh")
        assert response.status_code == 200
        data = response.json()["data"]
        assert "access_token" in data
        assert "refresh_token" not in data
        assert "refresh_token=" in response.headers.get("set-cookie", "")

    async def test_refresh_with_access_token_fails(self, client: AsyncClient, db: AsyncSession):
        from app.utils.security import create_access_token

        account = Account(
            username="refresh_fail",
            password=hash_password("pass"),
            full_name="Fail",
            role=1,
            status=1,
        )
        db.add(account)
        await db.flush()

        access_token = create_access_token({
            "sub": str(account.account_id),
            "username": account.username,
            "role": account.role,
        })

        response = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": access_token,
        })
        assert response.status_code == 401

    async def test_refresh_with_invalid_token_fails(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": "totally.invalid.token",
        })
        assert response.status_code == 401

    async def test_refresh_without_cookie_or_body_fails(self, client: AsyncClient):
        response = await client.post("/api/v1/auth/refresh")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/auth/me
# ---------------------------------------------------------------------------

class TestGetMe:
    async def test_get_me_authenticated(
        self, client: AsyncClient, landlord_user: Account, landlord_token: str
    ):
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {landlord_token}"},
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["username"] == landlord_user.username
        assert data["role"] == landlord_user.role

    async def test_get_me_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401

    async def test_get_me_invalid_token(self, client: AsyncClient):
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer bad.token.here"},
        )
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PUT /api/v1/auth/change-password
# ---------------------------------------------------------------------------

class TestChangePassword:
    async def test_change_password_success(
        self, client: AsyncClient, landlord_user: Account, landlord_token: str
    ):
        response = await client.put(
            "/api/v1/auth/change-password",
            headers={"Authorization": f"Bearer {landlord_token}"},
            json={"old_password": "Landlord@123", "new_password": "NewPass@456"},
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_change_password_wrong_old_password(
        self, client: AsyncClient, landlord_user: Account, landlord_token: str
    ):
        response = await client.put(
            "/api/v1/auth/change-password",
            headers={"Authorization": f"Bearer {landlord_token}"},
            json={"old_password": "WrongOld@999", "new_password": "NewPass@456"},
        )
        assert response.status_code == 400

    async def test_change_password_unauthenticated(self, client: AsyncClient):
        response = await client.put(
            "/api/v1/auth/change-password",
            json={"old_password": "any", "new_password": "any"},
        )
        assert response.status_code == 401
