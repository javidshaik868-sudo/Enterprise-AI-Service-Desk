import os
from unittest.mock import patch

import jwt
import pytest

from backend.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_verifies_without_storing_plaintext() -> None:
    password = "Correct horse battery staple!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong password", hashed)


def test_access_token_has_expiring_issuer_and_subject() -> None:
    with patch.dict(os.environ, {"JWT_SECRET_KEY": "x" * 48}):
        token = create_access_token(42, expires_minutes=5)
        claims = decode_access_token(token)

    assert claims["sub"] == "42"
    assert claims["iss"] == "enterprise-ai-copilot"


def test_access_token_rejects_weak_secret() -> None:
    with patch.dict(os.environ, {"JWT_SECRET_KEY": "too-short"}):
        with pytest.raises(RuntimeError, match="at least 32 bytes"):
            create_access_token(42)


def test_access_token_rejects_expired_token() -> None:
    with patch.dict(os.environ, {"JWT_SECRET_KEY": "x" * 48}):
        token = create_access_token(42, expires_minutes=-1)
        with pytest.raises(jwt.ExpiredSignatureError):
            decode_access_token(token)
