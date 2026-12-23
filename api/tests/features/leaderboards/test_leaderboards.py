from __future__ import annotations

import asyncio

import pytest
import respx
from httpx import ASGITransport, AsyncClient

from app.main import create_app

API = "https://api.intra.42.fr"


@pytest.fixture(autouse=True)
def intra():
    """Every call here may start a background refresh: 42 is always mocked."""
    with respx.mock(assert_all_called=False) as mock:
        mock.post(f"{API}/oauth/token").respond(
            200, json={"access_token": "app", "expires_in": 7200}
        )
        for login, wallet, level in (("alice", 120, 4.256), ("bob", 500, 2.0)):
            mock.get(f"{API}/v2/users/{login}").respond(
                200,
                json={
                    "id": 1,
                    "login": login,
                    "wallet": wallet,
                    "correction_point": 0,
                    "cursus_users": [
                        {"cursus_id": 21, "level": level, "cursus": {"slug": "42cursus"}}
                    ],
                },
            )
            mock.get(url__startswith=f"{API}/v2/users/{login}/locations_stats").respond(
                200, json={"2026-11-20": "01:00:00.000000"}
            )
        yield mock


async def _stats(client, wait_for_42=False):
    body = (await client.get("/students/stats")).json()
    for _ in range(100):
        if not wait_for_42 or body["intra_ready"]:
            break
        await asyncio.sleep(0.02)
        body = (await client.get("/students/stats")).json()
    await asyncio.gather(*(asyncio.all_tasks() - {asyncio.current_task()}))
    return body


def _values(rows):
    return [(row["login"], row["value"]) for row in rows]


async def test_requires_login(anon):
    assert (await anon.get("/students/stats")).status_code == 401


async def test_board_rankings_and_places(client, users, new_post):
    alice, bob = users["alice"], users["bob"]
    first = await new_post()
    await new_post()
    await client.post(f"/posts/{first['id']}/like")  # own like: not counted
    client.auth_ctx.current = bob
    await new_post()
    await client.post(f"/posts/{first['id']}/like")
    await client.post(f"/posts/{first['id']}/comments", json={"content": "daje"})
    await client.post("/users/alice/follow")

    body = await _stats(client)  # as bob
    assert _values(body["followers"]) == [(alice.login, 1)]
    assert _values(body["daje"]) == [("alice", 1)]
    assert _values(body["posts"]) == [("alice", 2), ("bob", 1)]
    assert _values(body["comments"]) == [("bob", 1)]
    assert body["standings"]["bob"]["posts"] == {"rank": 2, "value": 1}
    assert body["ranked"]["posts"] == 2


async def test_42_rankings_arrive_after_the_first_refresh(client):
    first = (await client.get("/students/stats")).json()
    assert first["intra_ready"] is False and first["wallet"] == []
    body = await _stats(client, wait_for_42=True)
    assert body["intra_updated_at"]
    assert _values(body["wallet"]) == [("bob", 500), ("alice", 120)]
    assert _values(body["level"]) == [("alice", 4.26), ("bob", 2.0)]
    assert _values(body["cluster"]) == [("alice", 3600), ("bob", 3600)]
    assert body["correction"] == []  # zero is not ranked


async def test_the_snapshot_survives_a_restart(client, intra):
    await _stats(client, wait_for_42=True)
    intra.get(url__startswith=f"{API}/v2/users/").respond(500)
    async with AsyncClient(
        transport=ASGITransport(app=_new_app(client)), base_url="http://test"
    ) as restarted:
        body = (await restarted.get("/students/stats")).json()
    assert body["intra_ready"] is True
    assert _values(body["wallet"]) == [("bob", 500), ("alice", 120)]


def _new_app(client):
    app = create_app()
    app.dependency_overrides = client._transport.app.dependency_overrides
    return app
