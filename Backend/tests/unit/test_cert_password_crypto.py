"""Roundtrip test for cert password Fernet wrapper."""

import os

import pytest

# Ensure SECRET_KEY meets validation before importing the module
os.environ.setdefault("SECRET_KEY", "x" * 64)
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")


def test_encrypt_decrypt_roundtrip():
    from app.application.services.cert_password_crypto import (
        decrypt_password,
        encrypt_password,
    )

    plain = "supersecret-p12-pw-#@!"
    token = encrypt_password(plain)
    assert token != plain
    assert decrypt_password(token) == plain


def test_encrypt_rejects_none():
    from app.application.services.cert_password_crypto import encrypt_password

    with pytest.raises(ValueError):
        encrypt_password(None)  # type: ignore[arg-type]


def test_different_plaintext_yields_different_ciphertext():
    from app.application.services.cert_password_crypto import encrypt_password

    a = encrypt_password("a")
    b = encrypt_password("b")
    assert a != b
