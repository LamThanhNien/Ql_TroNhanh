"""Symmetric wrap/unwrap of CA cert passwords using app SECRET_KEY.

Fernet (AES-128-CBC + HMAC-SHA256) keyed by PBKDF2-HMAC-SHA256 over the configured
``settings.secret_key``. The Fernet key never leaves the process; only the encrypted
ciphertext is persisted in ``landlord_certificates.cert_password_encrypted``.

Threat model: protects against database leak / backup theft. Does NOT protect against
SECRET_KEY compromise — if the secret leaks, all stored passwords leak too. Acceptable
for single-landlord scope (Verify.md mục 7).
"""

from __future__ import annotations

import base64

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.config import get_settings


_SALT = b"qlt-cert-pw-v1"  # static salt is acceptable; SECRET_KEY itself is the secret


def _fernet() -> Fernet:
    secret = get_settings().secret_key.encode("utf-8")
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=_SALT, iterations=200_000)
    raw_key = kdf.derive(secret)
    return Fernet(base64.urlsafe_b64encode(raw_key))


def encrypt_password(plaintext: str) -> str:
    if plaintext is None:
        raise ValueError("plaintext password required")
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_password(token: str) -> str:
    return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
