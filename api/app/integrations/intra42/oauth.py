"""The OAuth2 authorization-code flow and the logged-in student's ``/me``."""

from __future__ import annotations

import logging
from urllib.parse import urlencode

import httpx

from ...core.config import Settings
from .client import API_ROOT, HTTP_TIMEOUT, USER_AGENT
from .errors import IntraAuthRequired
from .parsing import parse_campus
from .types import Me, TokenBundle

logger = logging.getLogger("app.intra.oauth")

AUTHORIZE_URL = f"{API_ROOT}/oauth/authorize"
TOKEN_URL = f"{API_ROOT}/oauth/token"
ME_URL = f"{API_ROOT}/v2/me"


def authorize_url(settings: Settings, state: str) -> str:
    params = {
        "client_id": settings.forty_two_uid,
        "redirect_uri": settings.forty_two_callback_url,
        "response_type": "code",
        "scope": settings.oauth_scope,
        "state": state,
    }
    return f"{AUTHORIZE_URL}?{urlencode(params)}"


async def _send(method: str, url: str, **kwargs) -> dict:
    """One request to 42; any failure means the flow can't continue."""
    try:
        async with httpx.AsyncClient(
            timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}
        ) as client:
            response = await client.request(method, url, **kwargs)
    except httpx.HTTPError as exc:
        logger.warning("42 unreachable (%s): %s", url, exc)
        raise IntraAuthRequired("42 unreachable") from exc
    if response.status_code != 200:
        # 42's error bodies carry no secrets (e.g. {"error": "invalid_client"}).
        logger.warning("42 %s answered %s: %s", url, response.status_code, response.text[:300])
        raise IntraAuthRequired("42 rejected the request")
    try:
        data = response.json()
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise IntraAuthRequired("Unexpected answer from 42")
    return data


async def _token(settings: Settings, grant: dict[str, str]) -> TokenBundle:
    data = await _send(
        "POST",
        TOKEN_URL,
        data={
            **grant,
            "client_id": settings.forty_two_uid,
            "client_secret": settings.forty_two_secret,
        },
    )
    access = data.get("access_token")
    if not isinstance(access, str) or not access:
        raise IntraAuthRequired("Token response has no access_token")
    return TokenBundle(access, data.get("refresh_token"), int(data.get("expires_in", 7200)))


async def exchange_code(settings: Settings, code: str) -> TokenBundle:
    grant = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.forty_two_callback_url,
    }
    return await _token(settings, grant)


async def refresh_token(settings: Settings, refresh: str) -> TokenBundle:
    """A new bundle; keeps the old refresh token when 42 sends none."""
    bundle = await _token(settings, {"grant_type": "refresh_token", "refresh_token": refresh})
    return TokenBundle(bundle.access_token, bundle.refresh_token or refresh, bundle.expires_in)


async def fetch_me(access_token: str) -> Me:
    data = await _send("GET", ME_URL, headers={"Authorization": f"Bearer {access_token}"})
    login = data.get("login")
    if not isinstance(login, str) or not login:
        raise IntraAuthRequired("Unexpected /me payload")
    campus, campus_ids = parse_campus(data)
    return Me(
        login=login,
        display_name=data.get("displayname") or data.get("usual_full_name"),
        campus=campus,
        campus_ids=campus_ids,
    )
