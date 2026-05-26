from datetime import datetime

from app.domain.entities.activity_log import ActivityLog


def test_activity_log_construction():
    log = ActivityLog(
        id=1,
        account_id=2,
        username="admin",
        action="LOGIN",
        target_type="account",
        target_id=2,
        description="user logged in",
        ip_address="1.2.3.4",
        created_date=datetime(2026, 1, 1, 12, 0, 0),
    )
    assert log.id == 1
    assert log.action == "LOGIN"
    assert log.ip_address == "1.2.3.4"


def test_activity_log_optional_fields():
    log = ActivityLog(id=None, action="PING")
    assert log.account_id is None
    assert log.target_id is None
    assert log.description is None
