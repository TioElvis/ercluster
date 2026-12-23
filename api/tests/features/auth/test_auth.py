"""Login flow (42 mocked), campus gate, stored tokens and logout."""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

import pytest
import respx
from httpx import Response
from sqlalchemy import select

from app.core import crypto
from app.core.config import get_settings
from app.core.database import get_sessionmaker
from app.features.users import service as users_service
from app.registry import User

API = "https://api.intra.42.fr"
ME = {
    "id": 2001,
    "login": "rspqr",
    "email": "rspqr@student.example.test",
    "displayname": "Romolo SPQR",
    "image": {"link": "https://cdn.intra.42.fr/users/rspqr.jpg"},
    "campus": [{"id": 61, "name": "Roma"}],
    "campus_users": [{"campus_id": 61, "is_primary": True}],
}


async def _login(anon, me=ME, token_status=200, state=None):
    start = await anon.get("/auth/login")
    real_state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    with respx.mock(assert_all_called=False) as mock:
        mock.post(f"{API}/oauth/token").mock(
            return_value=Response(
                token_status,
                json={"access_token": "intra-access", "refresh_token": "intra-refresh",
                      "expires_in": 7200},
            )
        )
        mock.get(f"{API}/v2/me").mock(return_value=Response(200, json=me))
        return await anon.get(
            "/auth/callback", params={"code": "c", "state": state or real_state}
        )


async def test_login_creates_the_session_and_minimal_account(engine, anon):
    callback = await _login(anon)
    assert callback.headers["location"] == "http://localhost:3000"

    body = (await anon.get("/me")).json()
    assert (body["login"], body["campus"], body["avatar_url"]) == ("rspqr", "Roma", None)
    assert not {"email", "intra_id"} & body.keys()

    async with get_sessionmaker()() as session:
        user = await session.scalar(select(User))
        assert "intra-access" not in user.intra_access_token_enc
        assert crypto.decrypt(user.intra_refresh_token_enc) == "intra-refresh"


@pytest.mark.parametrize(
    "kwargs, reason",
    [
        ({"me": {**ME, "campus": [{"id": 1}], "campus_users": []}}, "campus"),
        ({"state": "forged"}, "state"),
        ({"token_status": 401}, "oauth"),
    ],
)
async def test_refused_logins(engine, anon, kwargs, reason):
    callback = await _login(anon, **kwargs)
    assert f"auth_error={reason}" in callback.headers["location"]
    assert not anon.cookies.get("access_token")


async def test_denied_on_42(anon):
    callback = await anon.get("/auth/callback", params={"error": "access_denied"})
    assert "auth_error=denied" in callback.headers["location"]


async def test_logout_revokes_the_session(engine, anon):
    await _login(anon)
    copied = anon.cookies.get("access_token")
    assert (await anon.post("/auth/logout")).status_code == 200
    reused = await anon.get("/me", cookies={"access_token": copied})
    assert reused.status_code == 401


async def test_protected_routes_need_a_session(anon, engine):
    assert (await anon.get("/me")).status_code == 401
    assert (await anon.get("/me", cookies={"access_token": "junk"})).status_code == 401
    assert (await anon.post("/me/avatar", json={"style": "male"})).status_code == 401


async def test_expired_token_is_refreshed(users):
    with respx.mock as mock:
        mock.post(f"{API}/oauth/token").mock(
            return_value=Response(200, json={"access_token": "new", "expires_in": 7200})
        )
        async with get_sessionmaker()() as session:
            user = await session.get(User, users["alice"].id)
            user.intra_refresh_token_enc = crypto.encrypt("old-refresh")
            settings = get_settings()
            assert await users_service.valid_access_token(session, settings, user) == "new"
            assert await users_service.valid_access_token(session, settings, user) == "new"
        assert mock.calls.call_count == 1
