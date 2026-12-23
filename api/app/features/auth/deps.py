"""The authentication gate and per-student rate limits, used by every router."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from ...core import ratelimit
from ...core.deps import SessionDep, SettingsDep
from ...core.security import TokenError, decode_claims
from ..users import service as users
from ..users.models import User


def _not_authenticated() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Non sei autenticato. Accedi con 42 pe' entrà in cluster.",
    )


async def get_current_user(request: Request, settings: SettingsDep, session: SessionDep) -> User:
    """The student of the signed session cookie; anything off is a 401."""
    token = request.cookies.get(settings.cookie_name)
    if not token:
        raise _not_authenticated()
    try:
        user_id, version = decode_claims(settings, token)
    except TokenError as exc:
        raise _not_authenticated() from exc
    user = await users.get_by_id(session, user_id)
    if user is None or user.token_version != version:
        raise _not_authenticated()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def _per_student(limiter: ratelimit.FixedWindowRateLimiter):
    async def dependency(user: CurrentUser) -> None:
        limiter.check_key(f"user:{user.id}")

    return dependency


# Use as ``dependencies=[Depends(LimitWrites)]``.
LimitPosts = _per_student(ratelimit.post_limiter)
LimitComments = _per_student(ratelimit.comment_limiter)
LimitWrites = _per_student(ratelimit.write_limiter)
LimitSearch = _per_student(ratelimit.search_limiter)
LimitPush = _per_student(ratelimit.push_limiter)
