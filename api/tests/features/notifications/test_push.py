from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from pywebpush import WebPushException
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import get_sessionmaker
from app.features.notifications import push
from app.features.notifications.models import PushSubscription

from .conftest import ENDPOINT


async def _subscriptions() -> list[PushSubscription]:
    async with get_sessionmaker()() as session:
        query = select(PushSubscription).order_by(PushSubscription.created_at)
        return list(await session.scalars(query))


async def test_key(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "vapid_public_key", "")
    assert (await client.get("/notifications/push/key")).json() == {"public_key": None}
    monkeypatch.setattr(get_settings(), "vapid_public_key", "public")
    assert (await client.get("/notifications/push/key")).json() == {"public_key": "public"}


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://fcm.googleapis.com/x",
        "https://localhost/x",
        "https://169.254.169.254/latest",
        "https://evil.example/x",
        "https://fcm.googleapis.com.evil.example/x",
        "https://user@fcm.googleapis.com/x",
        "https://evil.example@a.push.apple.com/x",
        "https://fcm.googleapis.com:8443/x",
        "https://evil.example\\@a.push.apple.com/x",
    ],
)
async def test_rejects_untrusted_endpoints(subscribe, endpoint):
    assert (await subscribe(endpoint)).status_code == 422
    assert await _subscriptions() == []


@pytest.mark.parametrize(
    "endpoint",
    [
        ENDPOINT,
        "https://updates.push.services.mozilla.com/wpush/v2/x",
        "https://wns2-par02p.notify.windows.com/w/?token=x",
        "https://web.push.apple.com/x",
    ],
)
async def test_accepts_browser_push_services(subscribe, endpoint):
    assert (await subscribe(endpoint)).status_code == 204


async def test_a_browser_moves_to_whoever_logged_in(client, users, subscribe):
    await subscribe()
    client.auth_ctx.current = users["bob"]
    await subscribe(lang="en")
    assert [(s.user_id, s.lang) for s in await _subscriptions()] == [(users["bob"].id, "en")]


async def test_oldest_subscriptions_are_dropped(subscribe):
    base = datetime.now(timezone.utc) - timedelta(days=1)
    for i in range(push.MAX_SUBSCRIPTIONS_PER_USER + 2):
        await subscribe(f"{ENDPOINT}-{i}")
        # SQLite's clock has 1 s resolution: space the rows out.
        async with get_sessionmaker()() as session:
            row = await session.scalar(
                select(PushSubscription).where(PushSubscription.endpoint == f"{ENDPOINT}-{i}")
            )
            row.created_at = base + timedelta(minutes=i)
            await session.commit()
    found = await _subscriptions()
    assert len(found) == push.MAX_SUBSCRIPTIONS_PER_USER
    assert found[0].endpoint == f"{ENDPOINT}-2"


async def test_unsubscribe_only_your_own(client, users, subscribe):
    await subscribe()
    client.auth_ctx.current = users["bob"]
    await client.post("/notifications/push/unsubscribe", json={"endpoint": ENDPOINT})
    assert len(await _subscriptions()) == 1
    client.auth_ctx.current = users["alice"]
    await client.post("/notifications/push/unsubscribe", json={"endpoint": ENDPOINT})
    assert await _subscriptions() == []


async def test_follow_is_pushed_to_the_followee(client, users, subscribe, push_on):
    client.auth_ctx.current = users["bob"]
    await subscribe(lang="en")
    client.auth_ctx.current = users["alice"]
    await subscribe(f"{ENDPOINT}-alice")
    await client.post("/users/bob/follow")

    [(endpoint, payload)] = push_on
    assert endpoint == ENDPOINT
    assert (payload["title"], payload["body"], payload["url"]) == (
        "ercluster",
        "@alice started following you",
        "/u/alice",
    )


async def test_comment_is_pushed_with_a_link_to_the_post(
    client, users, subscribe, push_on, new_post
):
    post = await new_post()
    await subscribe()
    client.auth_ctx.current = users["bob"]
    await client.post(f"/posts/{post['id']}/comments", json={"content": "c"})
    [(_, payload)] = push_on
    assert payload["url"] == f"/post/{post['id']}"
    assert payload["body"] == "@bob ha commentato un tuo post"


@pytest.mark.parametrize("status_code,remaining", [(410, 0), (404, 0), (500, 1)])
async def test_gone_subscriptions_are_deleted(
    client, users, subscribe, push_on, monkeypatch, status_code, remaining
):
    def _fail(*_args):
        raise WebPushException("nope", response=SimpleNamespace(status_code=status_code))

    monkeypatch.setattr(push, "_send", _fail)
    client.auth_ctx.current = users["bob"]
    await subscribe()
    client.auth_ctx.current = users["alice"]
    assert (await client.post("/users/bob/follow")).status_code == 204
    assert len(await _subscriptions()) == remaining
