from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

import pytest
from httpx import Response

from app.integrations.intra42 import oauth, user_actions
from app.integrations.intra42.errors import IntraApiError, IntraAuthRequired

from .conftest import API


def test_authorize_url(settings):
    query = parse_qs(urlsplit(oauth.authorize_url(settings, "s1")).query)
    assert query["state"] == ["s1"] and query["scope"] == ["public profile"]
    assert query["redirect_uri"] == ["http://localhost:9000/auth/callback"]


async def test_exchange_refresh_and_me(intra, settings):
    assert (await oauth.exchange_code(settings, "code")).access_token == "app"
    assert (await oauth.refresh_token(settings, "keep")).refresh_token == "keep"
    intra.get(f"{API}/v2/me").mock(
        return_value=Response(200, json={"login": "alice", "campus": [{"id": 61, "name": "Roma"}]})
    )
    me = await oauth.fetch_me("token")
    assert (me.login, me.campus, me.campus_ids) == ("alice", "Roma", frozenset({61}))


async def test_rejected_me(intra):
    intra.get(f"{API}/v2/me").mock(return_value=Response(401))
    with pytest.raises(IntraAuthRequired):
        await oauth.fetch_me("expired")


def _mock_subscribe(intra, status, body):
    intra.get(f"{API}/v2/me").mock(return_value=Response(200, json={"id": 5}))
    intra.post(f"{API}/v2/events_users").mock(return_value=Response(status, json=body))


async def test_subscribe(intra):
    _mock_subscribe(intra, 201, {"id": 77, "event_id": 1, "user_id": 5})
    assert await user_actions.subscribe("token", "alice", 1) == 77


@pytest.mark.parametrize("status, error", [(403, IntraAuthRequired), (500, IntraApiError)])
async def test_subscribe_errors(intra, status, error):
    _mock_subscribe(intra, status, {})
    with pytest.raises(error):
        await user_actions.subscribe("token", "alice", 1)


async def test_already_registered_recovers_the_id(intra):
    _mock_subscribe(intra, 422, {})
    intra.get(url__startswith=f"{API}/v2/users/alice/events_users").mock(
        return_value=Response(200, json=[{"id": 8}])
    )
    assert await user_actions.subscribe("token", "alice", 1) == 8


async def test_cancelling_a_missing_registration_succeeds(intra):
    intra.delete(f"{API}/v2/events_users/3").mock(return_value=Response(404))
    await user_actions.unsubscribe("token", 3)
