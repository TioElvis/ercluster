"""Who is told what, seen through the routes that cause it."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from app.core.database import get_sessionmaker
from app.features.notifications.models import Notification, NotificationType
from app.features.users.models import PostNotify
from app.registry import User


async def _person(login, **values) -> User:
    async with get_sessionmaker()() as session:
        user = User(login=login, **values)
        session.add(user)
        await session.commit()
    return user


async def _page(client, user, **params):
    client.auth_ctx.current = user
    return (await client.get("/notifications", params=params)).json()


def _kinds(page):
    return sorted((item["type"], item["actor"]["login"]) for item in page["items"])


def _types(page):
    return {item["type"] for item in page["items"]}


@pytest.mark.parametrize(
    "method,url",
    [
        ("GET", "/notifications"),
        ("GET", "/notifications/unread-count"),
        ("POST", "/notifications/read-all"),
        ("GET", "/notifications/settings"),
        ("GET", "/notifications/push/key"),
    ],
)
async def test_requires_login(anon, method, url):
    assert (await anon.request(method, url)).status_code == 401


async def test_follow_notifies_once(client, users):
    await client.post("/users/bob/follow")
    await client.post("/users/bob/follow")
    page = await _page(client, users["bob"])
    assert _kinds(page) == [("follow", "alice")] and page["unread"] == 1
    assert page["items"][0]["post_id"] is None


async def test_new_post_reaches_followers_and_those_who_want_all(client, users, new_post):
    everything = await _person("carol", notify_posts=PostNotify.ALL)
    stranger = await _person("dan")
    await client.post("/users/bob/follow")
    client.auth_ctx.current = users["bob"]
    post = await new_post()

    assert _kinds(await _page(client, users["alice"])) == [("post", "bob")]
    page = await _page(client, everything)
    assert _kinds(page) == [("post", "bob")] and page["items"][0]["post_id"] == post["id"]
    assert (await _page(client, stranger))["items"] == []
    assert _kinds(await _page(client, users["bob"])) == [("follow", "alice")]


async def test_comments_and_replies(client, users, new_post):
    carol = await _person("carol")
    post = await new_post()  # by alice
    url = f"/posts/{post['id']}/comments"
    client.auth_ctx.current = users["bob"]
    first = (await client.post(url, json={"content": "uno"})).json()
    client.auth_ctx.current = carol
    await client.post(url, json={"content": "due", "parent_id": first["id"]})

    assert _kinds(await _page(client, users["alice"])) == [
        ("comment", "bob"),
        ("comment", "carol"),
    ]
    assert _kinds(await _page(client, users["bob"])) == [("reply", "carol")]


async def test_replying_to_the_post_author_notifies_once(client, users, new_post):
    post = await new_post()
    url = f"/posts/{post['id']}/comments"
    mine = (await client.post(url, json={"content": "io"})).json()  # own: silent
    client.auth_ctx.current = users["bob"]
    await client.post(url, json={"content": "tu", "parent_id": mine["id"]})
    assert _kinds(await _page(client, users["alice"])) == [("comment", "bob")]


async def test_settings_are_saved_and_respected(client, users, new_post):
    changes = {"notify_follows": False, "notify_comments": False, "notify_posts": "off"}
    client.auth_ctx.current = users["bob"]
    assert (await client.patch("/notifications/settings", json=changes)).json() == changes
    assert (await client.get("/notifications/settings")).json() == changes
    post = await new_post()  # by bob
    client.auth_ctx.current = users["alice"]
    await client.post("/users/bob/follow")
    await client.post(f"/posts/{post['id']}/comments", json={"content": "c"})
    assert (await _page(client, users["bob"]))["items"] == []


async def test_read_all(client, users):
    await client.post("/users/bob/follow")
    client.auth_ctx.current = users["bob"]
    assert (await client.post("/notifications/read-all")).status_code == 204
    assert (await client.get("/notifications/unread-count")).json() == {"unread": 0}


async def _add(users, *rows):
    async with get_sessionmaker()() as session:
        for kind, days in rows:
            session.add(
                Notification(
                    recipient_id=users["bob"].id,
                    actor_id=users["alice"].id,
                    type=kind,
                    created_at=datetime.now(timezone.utc) - timedelta(days=days),
                )
            )
        await session.commit()


async def test_tabs_and_pages(client, users):
    await _add(users, *((kind, i / 100) for i, kind in enumerate(NotificationType)))
    assert _types(await _page(client, users["bob"], filter="posts")) == {"post"}
    assert _types(await _page(client, users["bob"], filter="comments")) == {"comment", "reply"}
    first = await _page(client, users["bob"], limit=3)
    rest = await _page(client, users["bob"], limit=3, cursor=first["next_cursor"])
    assert len(first["items"]) == 3 and len(rest["items"]) == 1
    assert rest["next_cursor"] is None


async def test_old_ones_are_hidden_and_purged(client, users):
    await _add(users, (NotificationType.FOLLOW, 8), (NotificationType.FOLLOW, 0))
    page = await _page(client, users["bob"])
    assert len(page["items"]) == 1 and page["unread"] == 1
    async with get_sessionmaker()() as session:
        assert await session.scalar(select(func.count(Notification.id))) == 1
