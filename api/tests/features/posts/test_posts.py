"""Posts, likes and ownership."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from app.core.database import get_sessionmaker
from app.registry import Post


async def test_create_and_list(client, new_post):
    created = await new_post(title="Peer learning")
    assert (created["is_mine"], created["like_count"], created["post_type"]) == (True, 0, "post")
    page = (await client.get("/posts")).json()
    assert [p["id"] for p in page["items"]] == [created["id"]]
    assert page["next_cursor"] is None


async def test_validation(client, new_post):
    for payload in ({}, {"title": "  "}, {"title": "t", "category": "nope"}):
        response = await client.post("/posts", json={"category": "studio", **payload})
        assert response.status_code == 422
    assert (await new_post(content="   "))["content"] == ""


async def test_category_multi_filter(client, new_post):
    for category in ("studio", "evento_casuale", "mercatino"):
        await new_post(category=category)
    page = await client.get("/posts", params=[("category", "studio"), ("category", "mercatino")])
    assert {p["category"] for p in page.json()["items"]} == {"studio", "mercatino"}


async def test_update(client, new_post):
    url = f"/posts/{(await new_post())['id']}"
    cleared = (await client.patch(url, json={"content": ""})).json()
    assert (cleared["content"], cleared["title"]) == ("", "Titolo")
    for title in (None, " "):
        assert (await client.patch(url, json={"title": title})).status_code == 422


async def test_like_toggle(client, new_post):
    url = f"/posts/{(await new_post())['id']}/like"
    assert (await client.post(url)).json() == {"liked": True, "like_count": 1}
    assert (await client.post(url)).json() == {"liked": False, "like_count": 0}


async def test_only_the_author_changes_a_post(client, users, new_post):
    post = await new_post()
    url = f"/posts/{post['id']}"
    client.auth_ctx.current = users["bob"]
    assert (await client.patch(url, json={"content": "hijack"})).status_code == 403
    assert (await client.delete(url)).status_code == 403
    assert (await client.post(f"{url}/like")).json()["liked"] is True

    client.auth_ctx.current = users["alice"]
    assert (await client.delete(url)).status_code == 204  # with its likes
    assert (await client.get(url)).status_code == 404


async def test_missing_post(client):
    url = f"/posts/{uuid.uuid4()}"
    assert (await client.get(url)).status_code == 404
    assert (await client.post(f"{url}/like")).status_code == 404


async def test_pagination_follows_creation_time_not_ids(client, users):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    async with get_sessionmaker()() as session:
        session.add_all(
            Post(author_id=users["alice"].id, title=f"t{n}", content="", category="off_topic",
                 created_at=start + timedelta(minutes=n))
            for n in range(7)
        )
        await session.commit()
    seen, cursor = [], None
    while True:
        params = {"limit": 3} | ({"cursor": cursor} if cursor else {})
        page = (await client.get("/posts", params=params)).json()
        seen += [p["title"] for p in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert seen == [f"t{n}" for n in range(6, -1, -1)]


async def test_creation_is_rate_limited(client):
    body = {"title": "t", "category": "studio"}
    codes = [(await client.post("/posts", json=body)).status_code for _ in range(12)]
    assert codes[0] == 201 and codes[-1] == 429
