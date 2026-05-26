"""
Integration tests for /api/v1/notifications/* endpoints.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Account, Notification


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _setup_notification(
    db: AsyncSession,
    receiver_id: int,
    sender_id: int | None = None,
    title: str = "Test notification",
    content: str = "Test content",
    type_: int = 0,
    is_read: bool = False,
) -> Notification:
    notif = Notification(
        receiver_id=receiver_id,
        sender_id=sender_id,
        title=title,
        content=content,
        type=type_,
        is_read=is_read,
    )
    db.add(notif)
    await db.flush()
    return notif


# ---------------------------------------------------------------------------
# POST /api/v1/notifications  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestCreateNotification:
    async def test_create_notification_landlord(
        self, client: AsyncClient, db: AsyncSession,
        landlord_token: str, tenant_user: Account,
    ):
        response = await client.post(
            "/api/v1/notifications",
            headers=_auth(landlord_token),
            json={
                "receiver_id": tenant_user.account_id,
                "title": "Rent reminder",
                "content": "Please pay your rent by March 25.",
                "type": 1,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        data = body["data"]
        assert data["receiver_id"] == tenant_user.account_id
        assert data["title"] == "Rent reminder"
        assert data["is_read"] is False

    async def test_create_notification_admin(
        self, client: AsyncClient, db: AsyncSession,
        admin_token: str, tenant_user: Account,
    ):
        response = await client.post(
            "/api/v1/notifications",
            headers=_auth(admin_token),
            json={
                "receiver_id": tenant_user.account_id,
                "title": "System notice",
                "content": "Scheduled maintenance tonight.",
                "type": 0,
            },
        )
        assert response.status_code == 200

    async def test_create_notification_tenant_forbidden(
        self, client: AsyncClient, db: AsyncSession,
        tenant_token: str, landlord_user: Account,
    ):
        response = await client.post(
            "/api/v1/notifications",
            headers=_auth(tenant_token),
            json={
                "receiver_id": landlord_user.account_id,
                "title": "Hello",
                "content": "Test",
            },
        )
        assert response.status_code == 403

    async def test_create_notification_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/notifications",
            json={
                "receiver_id": 1,
                "title": "Hello",
                "content": "Test",
            },
        )
        assert response.status_code == 401

    async def test_create_notification_with_type(
        self, client: AsyncClient, db: AsyncSession,
        landlord_token: str, tenant_user: Account,
    ):
        response = await client.post(
            "/api/v1/notifications",
            headers=_auth(landlord_token),
            json={
                "receiver_id": tenant_user.account_id,
                "title": "Bill notification",
                "content": "You have a new bill.",
                "type": 1,
            },
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["type"] == 1
        assert data["content"] == "You have a new bill."


# ---------------------------------------------------------------------------
# GET /api/v1/notifications  (any authenticated — returns own notifications)
# ---------------------------------------------------------------------------

class TestListNotifications:
    async def test_list_own_notifications_tenant(
        self, client: AsyncClient, db: AsyncSession,
        tenant_token: str, tenant_user: Account, landlord_user: Account,
    ):
        await _setup_notification(db, tenant_user.account_id, landlord_user.account_id, "N1", "C1")
        await _setup_notification(db, tenant_user.account_id, landlord_user.account_id, "N2", "C2")

        response = await client.get(
            "/api/v1/notifications", headers=_auth(tenant_token)
        )
        assert response.status_code == 200
        body = response.json()
        assert len(body["data"]) == 2
        assert all(n["receiver_id"] == tenant_user.account_id for n in body["data"])

    async def test_list_notifications_landlord_sees_own(
        self, client: AsyncClient, db: AsyncSession,
        landlord_token: str, landlord_user: Account, tenant_user: Account,
    ):
        # Notification for landlord
        await _setup_notification(db, landlord_user.account_id, title="For landlord")
        # Notification for tenant — landlord should NOT see this
        await _setup_notification(db, tenant_user.account_id, title="For tenant")

        response = await client.get(
            "/api/v1/notifications", headers=_auth(landlord_token)
        )
        body = response.json()
        assert all(n["receiver_id"] == landlord_user.account_id for n in body["data"])

    async def test_list_notifications_pagination(
        self, client: AsyncClient, db: AsyncSession,
        landlord_token: str, landlord_user: Account,
    ):
        for i in range(5):
            await _setup_notification(
                db, landlord_user.account_id, title=f"Notif {i}"
            )

        response = await client.get(
            "/api/v1/notifications?page=1&page_size=2",
            headers=_auth(landlord_token),
        )
        body = response.json()
        assert len(body["data"]) == 2
        assert body["pagination"]["total_items"] == 5

    async def test_list_notifications_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/notifications")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/v1/notifications/unread-count  (any authenticated)
# ---------------------------------------------------------------------------

class TestUnreadCount:
    async def test_unread_count(
        self, client: AsyncClient, db: AsyncSession,
        tenant_token: str, tenant_user: Account,
    ):
        await _setup_notification(db, tenant_user.account_id, is_read=False)
        await _setup_notification(db, tenant_user.account_id, is_read=False)
        await _setup_notification(db, tenant_user.account_id, is_read=True)

        response = await client.get(
            "/api/v1/notifications/unread-count", headers=_auth(tenant_token)
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["unread_count"] == 2

    async def test_unread_count_zero(
        self, client: AsyncClient, db: AsyncSession,
        landlord_token: str, landlord_user: Account,
    ):
        response = await client.get(
            "/api/v1/notifications/unread-count", headers=_auth(landlord_token)
        )
        assert response.status_code == 200
        assert response.json()["data"]["unread_count"] == 0


# ---------------------------------------------------------------------------
# PATCH /api/v1/notifications/{id}/read  (any authenticated)
# ---------------------------------------------------------------------------

class TestMarkRead:
    async def test_mark_as_read(
        self, client: AsyncClient, db: AsyncSession,
        tenant_token: str, tenant_user: Account,
    ):
        notif = await _setup_notification(db, tenant_user.account_id, is_read=False)

        response = await client.patch(
            f"/api/v1/notifications/{notif.notification_id}/read",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_mark_read_nonexistent(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.patch(
            "/api/v1/notifications/99999/read",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 404

    async def test_mark_read_unauthenticated(self, client: AsyncClient):
        response = await client.patch("/api/v1/notifications/1/read")
        assert response.status_code == 401


# ---------------------------------------------------------------------------
# PATCH /api/v1/notifications/read-all  (any authenticated)
# ---------------------------------------------------------------------------

class TestMarkAllRead:
    async def test_mark_all_read(
        self, client: AsyncClient, db: AsyncSession,
        tenant_token: str, tenant_user: Account,
    ):
        await _setup_notification(db, tenant_user.account_id, is_read=False, title="U1")
        await _setup_notification(db, tenant_user.account_id, is_read=False, title="U2")
        await _setup_notification(db, tenant_user.account_id, is_read=True, title="R1")

        response = await client.patch(
            "/api/v1/notifications/read-all",
            headers=_auth(tenant_token),
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_mark_all_read_when_none_unread(
        self, client: AsyncClient, db: AsyncSession,
        landlord_token: str, landlord_user: Account,
    ):
        response = await client.patch(
            "/api/v1/notifications/read-all",
            headers=_auth(landlord_token),
        )
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# POST /api/v1/notifications/broadcast  (Admin / Landlord)
# ---------------------------------------------------------------------------

class TestBroadcast:
    async def test_broadcast_to_all_tenants(
        self, client: AsyncClient, db: AsyncSession,
        landlord_token: str, tenant_user: Account,
    ):
        response = await client.post(
            "/api/v1/notifications/broadcast",
            headers=_auth(landlord_token),
            json={
                "title": "Water outage",
                "content": "Water will be off 9am-12pm tomorrow.",
                "type": 0,
                "target": "all_tenants",
            },
        )
        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_broadcast_tenant_forbidden(
        self, client: AsyncClient, tenant_token: str
    ):
        response = await client.post(
            "/api/v1/notifications/broadcast",
            headers=_auth(tenant_token),
            json={
                "title": "Hello",
                "content": "Test",
                "target": "all_tenants",
            },
        )
        assert response.status_code == 403

    async def test_broadcast_unauthenticated(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/notifications/broadcast",
            json={
                "title": "Hello",
                "content": "Test",
                "target": "all_tenants",
            },
        )
        assert response.status_code == 401
