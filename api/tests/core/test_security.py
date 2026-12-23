"""Session token and encryption."""

from __future__ import annotations

import uuid

import pytest

from app.core import crypto
from app.core.config import get_settings, load_settings
from app.core.security import TokenError, create_access_token, decode_claims

UID = uuid.UUID("12345678-1234-5678-1234-567812345678")


def _token() -> str:
    return create_access_token(get_settings(), user_id=UID, login="jdoe", token_version=3)


def test_jwt_roundtrip():
    assert decode_claims(get_settings(), _token()) == (UID, 3)


def test_jwt_rejects_tampering_and_wrong_secret():
    with pytest.raises(TokenError):
        decode_claims(get_settings(), _token() + "tamper")
    other = load_settings(jwt_secret="a-totally-different-secret-value-1234567890")
    with pytest.raises(TokenError):
        decode_claims(other, _token())


def test_encryption_roundtrip_and_garbage():
    assert crypto.decrypt(crypto.encrypt("42-token")) == "42-token"
    assert crypto.decrypt("not-a-ciphertext") is None
