from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError


_PASSWORD_HASHER = PasswordHasher()
_TOKEN_ISSUER = "enterprise-ai-copilot"


def hash_password(password: str) -> str:
    return _PASSWORD_HASHER.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _PASSWORD_HASHER.verify(password_hash, password)
    except (InvalidHashError, VerificationError, VerifyMismatchError):
        return False


def create_access_token(user_id: int, expires_minutes: int = 60) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iss": _TOKEN_ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, _signing_key(), algorithm="HS256")


def decode_access_token(token: str) -> dict[str, object]:
    return jwt.decode(
        token,
        _signing_key(),
        algorithms=["HS256"],
        issuer=_TOKEN_ISSUER,
        options={"require": ["exp", "iat", "iss", "sub"]},
    )


def validate_signing_key() -> None:
    _signing_key()


def _signing_key() -> str:
    key = os.environ.get("JWT_SECRET_KEY", "")
    if len(key.encode("utf-8")) < 32:
        raise RuntimeError("JWT_SECRET_KEY must contain at least 32 bytes.")
    return key
