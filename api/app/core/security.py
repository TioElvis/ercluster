"""Our session JWT and its cookie (never the 42 token, which stays server-side).

The algorithm is pinned on sign and verify, so a token can't be downgraded.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import Response
from jose import JWTError, jwt

from .config import Settings

_ISSUER = "ercluster"


class TokenError(Exception):
    """The session token is missing, malformed or expired."""


def create_access_token(
    settings: Settings, *, user_id: UUID, login: str, token_version: int = 0
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "login": login,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
        "iss": _ISSUER,
        "tv": token_version,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_claims(settings: Settings, token: str) -> tuple[UUID, int]:
    """Return ``(user_id, token_version)`` from a valid token, else raise."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            issuer=_ISSUER,
            options={"require_exp": True, "require_sub": True, "require_iss": True},
        )
    except JWTError as exc:
        raise TokenError("Invalid or expired session token") from exc
    try:
        user_id = UUID(str(payload.get("sub")))
    except ValueError as exc:
        raise TokenError("Token subject is missing or malformed") from exc
    version = payload.get("tv")
    if not isinstance(version, int) or isinstance(version, bool):
        raise TokenError("Token version is missing or malformed")
    return user_id, version


def set_auth_cookie(response: Response, settings: Settings, token: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        max_age=settings.jwt_expire_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        domain=settings.cookie_domain,
        path="/",
    )


def clear_auth_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(key=settings.cookie_name, domain=settings.cookie_domain, path="/")
