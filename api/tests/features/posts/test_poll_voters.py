"""Who can see the names behind a poll."""

from __future__ import annotations

from uuid import UUID

import pytest

from app.core.database import get_sessionmaker
from app.registry import Post


@pytest.fixture
def poll(new_post):
    async def _create(**overrides):
        fields = {"post_type": "poll", "poll_mode": "options", "options": ["a", "b"]}
        return await new_post(**(fields | overrides))

    return _create


async def _vote(client, users, post) -> str:
    """Bob votes the first option; returns the URL of its voters."""
    option = post["poll_options"][0]["id"]
    client.auth_ctx.current = users["bob"]
    await client.post(f"/posts/{post['id']}/poll/vote", json={"option_id": option})
    return f"/posts/{post['id']}/poll/options/{option}/voters"


async def test_public_voters(client, users, poll):
    url = await _vote(client, users, await poll(poll_public=True))
    assert [p["login"] for p in (await client.get(url)).json()] == ["bob"]


async def test_private_voters_only_for_the_author(client, users, poll):
    url = await _vote(client, users, await poll())
    assert (await client.get(url)).status_code == 403
    client.auth_ctx.current = users["alice"]
    assert [p["login"] for p in (await client.get(url)).json()] == ["bob"]


async def test_old_options_polls_stay_anonymous(client, users, poll):
    post = await poll()
    url = await _vote(client, users, post)
    async with get_sessionmaker()() as session:
        (await session.get(Post, UUID(post["id"]))).poll_public = None
        await session.commit()
    client.auth_ctx.current = users["alice"]
    assert (await client.get(url)).status_code == 403


async def test_voters_of_another_post(client, users, poll):
    first, second = await poll(poll_public=True), await poll(poll_public=True)
    option = second["poll_options"][0]["id"]
    url = f"/posts/{first['id']}/poll/options/{option}/voters"
    assert (await client.get(url)).status_code == 404
