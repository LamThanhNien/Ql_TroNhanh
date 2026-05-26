"""
Unit tests for app/utils/security.py

These are pure-function tests — no database or HTTP client needed.
"""

from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt
from pydantic import ValidationError

from app.config import Settings, get_settings
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

settings = get_settings()


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------

class TestHashPassword:
    def test_returns_string(self):
        result = hash_password("secret")
        assert isinstance(result, str)

    def test_hash_differs_from_plaintext(self):
        assert hash_password("secret") != "secret"

    def test_same_password_produces_different_hashes(self):
        """bcrypt uses a random salt each time."""
        h1 = hash_password("secret")
        h2 = hash_password("secret")
        assert h1 != h2


class TestVerifyPassword:
    def test_correct_password_returns_true(self):
        hashed = hash_password("mypassword")
        assert verify_password("mypassword", hashed) is True

    def test_wrong_password_returns_false(self):
        hashed = hash_password("mypassword")
        assert verify_password("wrongpassword", hashed) is False

    def test_empty_password_returns_false(self):
        hashed = hash_password("mypassword")
        assert verify_password("", hashed) is False


# ---------------------------------------------------------------------------
# Token creation
# ---------------------------------------------------------------------------

class TestCreateAccessToken:
    def test_returns_string(self):
        token = create_access_token({"sub": "1", "username": "u", "role": 1})
        assert isinstance(token, str)

    def test_token_type_is_access(self):
        token = create_access_token({"sub": "1", "username": "u", "role": 1})
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        assert payload["type"] == "access"

    def test_token_contains_sub(self):
        token = create_access_token({"sub": "42", "username": "u", "role": 0})
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        assert payload["sub"] == "42"

    def test_token_expiry_set(self):
        token = create_access_token({"sub": "1", "username": "u", "role": 1})
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        assert "exp" in payload

    def test_token_expires_within_configured_minutes(self):
        before = datetime.now(timezone.utc)
        token = create_access_token({"sub": "1", "username": "u", "role": 1})
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        expected_max = before + timedelta(minutes=settings.access_token_expire_minutes + 1)
        assert exp <= expected_max


class TestCreateRefreshToken:
    def test_returns_string(self):
        token = create_refresh_token({"sub": "1", "username": "u", "role": 1})
        assert isinstance(token, str)

    def test_token_type_is_refresh(self):
        token = create_refresh_token({"sub": "1", "username": "u", "role": 1})
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        assert payload["type"] == "refresh"

    def test_refresh_token_expires_later_than_access_token(self):
        data = {"sub": "1", "username": "u", "role": 1}
        access = create_access_token(data)
        refresh = create_refresh_token(data)
        access_payload = jwt.decode(access, settings.secret_key, algorithms=[settings.jwt_algorithm])
        refresh_payload = jwt.decode(refresh, settings.secret_key, algorithms=[settings.jwt_algorithm])
        assert refresh_payload["exp"] > access_payload["exp"]


# ---------------------------------------------------------------------------
# Token decoding
# ---------------------------------------------------------------------------

class TestDecodeToken:
    def test_valid_access_token_returns_payload(self):
        token = create_access_token({"sub": "5", "username": "alice", "role": 2})
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "5"
        assert payload["username"] == "alice"
        assert payload["type"] == "access"

    def test_valid_refresh_token_returns_payload(self):
        token = create_refresh_token({"sub": "5", "username": "alice", "role": 2})
        payload = decode_token(token)
        assert payload is not None
        assert payload["type"] == "refresh"

    def test_invalid_token_returns_none(self):
        assert decode_token("this.is.not.a.token") is None

    def test_empty_string_returns_none(self):
        assert decode_token("") is None

    def test_tampered_token_returns_none(self):
        token = create_access_token({"sub": "1", "username": "u", "role": 1})
        tampered = token[:-5] + "XXXXX"
        assert decode_token(tampered) is None

    def test_expired_token_returns_none(self):
        """Manually craft a token that is already expired."""
        expired_payload = {
            "sub": "1",
            "username": "u",
            "role": 1,
            "type": "access",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
        }
        expired_token = jwt.encode(
            expired_payload, settings.secret_key, algorithm=settings.jwt_algorithm
        )
        assert decode_token(expired_token) is None


class TestSecretKeyValidation:
    def test_rejects_short_secret_key(self):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, secret_key="short")

    def test_rejects_default_secret_value(self):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, secret_key="your-super-secret-key-change-in-production")
