"""OAuth2 login with 42 and logout."""

from __future__ import annotations

import hmac
import logging
import secrets

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import RedirectResponse

from ...core.config import Settings
from ...core.deps import SessionDep, SettingsDep
from ...core.errors import ForbiddenError
from ...core.ratelimit import auth_rate_limiter, client_ip
from ...core.security import clear_auth_cookie, set_auth_cookie
from ...integrations.intra42 import oauth
from ...integrations.intra42.errors import IntraAuthRequired
from . import service

logger = logging.getLogger("app.auth")

STATE_COOKIE = "oauth_state"

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(auth_rate_limiter)])


def _redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url=url, status_code=status.HTTP_302_FOUND)


def _failed(settings: Settings, reason: str) -> RedirectResponse:
    # A generic code the login page turns into copy; nothing leaks.
    return _redirect(f"{settings.frontend_url}/?auth_error={reason}")


@router.get("/login")
async def login(request: Request, settings: SettingsDep) -> RedirectResponse:
    # Lets the maintainer check TRUSTED_PROXY_HOPS after a deploy.
    logger.info(
        "Login started from %s (hops=%s)", client_ip(request), settings.trusted_proxy_hops
    )
    state = secrets.token_urlsafe(32)
    response = _redirect(oauth.authorize_url(settings, state))
    response.set_cookie(  # CSRF protection for the callback
        key=STATE_COOKIE,
        value=state,
        max_age=600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/auth",
    )
    return response


@router.get("/callback")
async def callback(
    request: Request,
    settings: SettingsDep,
    session: SessionDep,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    if error or not code or not state:
        return _failed(settings, "denied")
    expected = request.cookies.get(STATE_COOKIE)
    if not expected or not hmac.compare_digest(expected.encode(), state.encode()):
        return _failed(settings, "state")
    try:
        token = await service.login(session, settings, code)
    except ForbiddenError as exc:
        logger.info("Login refused: %s", exc)
        return _failed(settings, "campus")
    except IntraAuthRequired:
        return _failed(settings, "oauth")
    response = _redirect(settings.frontend_url)
    set_auth_cookie(response, settings, token)
    response.delete_cookie(STATE_COOKIE, path="/auth")
    return response


@router.post("/logout")
async def logout(
    request: Request, response: Response, settings: SettingsDep, session: SessionDep
) -> dict[str, str]:
    if token := request.cookies.get(settings.cookie_name):
        await service.revoke(session, settings, token)
    clear_auth_cookie(response, settings)
    return {"detail": "A presto, regà!"}
