from database.db import session_scope
from repository.mqtt_credential_repository import get_by_username, verify_password


def authenticate(username: str, password: str) -> bool:
    if not username or password is None:
        return False
    with session_scope() as session:
        cred = get_by_username(session, username)
        if cred is None:
            return False
        if cred.revoked_at is not None:
            return False
        return verify_password(password, cred.password_hash)
