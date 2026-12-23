from __future__ import annotations

from app.core.database import get_sessionmaker
from app.features.follows import service
from app.features.follows.models import Follow


async def _relation(user, viewer):
    async with get_sessionmaker()() as session:
        return await service.relation(session, user.id, viewer.id)


async def test_requires_login(anon):
    assert (await anon.post("/users/bob/follow")).status_code == 401


async def test_follow_and_unfollow(client, users):
    alice, bob = users["alice"], users["bob"]
    assert (await client.post("/users/bob/follow")).status_code == 204
    assert (await client.post("/users/bob/follow")).status_code == 204
    assert await _relation(bob, alice) == (1, 0, True)
    assert await _relation(alice, bob) == (0, 1, False)
    assert (await client.delete("/users/bob/follow")).status_code == 204
    assert (await client.delete("/users/bob/follow")).status_code == 204
    assert await _relation(bob, alice) == (0, 0, False)


async def test_self_and_unknown(client):
    assert (await client.post("/users/alice/follow")).status_code == 409
    assert (await client.post("/users/ghost/follow")).status_code == 404
    assert (await client.delete("/users/ghost/follow")).status_code == 404


async def test_concurrent_follow_counts_once(users, monkeypatch):
    alice, bob = users["alice"], users["bob"]
    async with get_sessionmaker()() as session:
        session.add(Follow(follower_id=alice.id, followee_id=bob.id))
        await session.commit()
    async with get_sessionmaker()() as session:
        real_get = session.get

        async def _not_there_yet(model, key, **kwargs):
            return None if model is Follow else await real_get(model, key, **kwargs)

        monkeypatch.setattr(session, "get", _not_there_yet)
        assert await service.follow(session, alice.id, "bob") == (bob.id, False)
