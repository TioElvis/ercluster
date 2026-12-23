"""``?q=`` over title, description, author and comments."""

from __future__ import annotations


async def _ids(client, **params):
    response = await client.get("/posts", params=params)
    assert response.status_code == 200, response.text
    return [p["id"] for p in response.json()["items"]]


async def test_title_and_description_any_case(client, new_post):
    a = await new_post(title="Peer Learning", content="boh")
    b = await new_post(title="boh", content="Cerco un Compagno")
    assert await _ids(client, q="peer learning") == [a["id"]]
    assert await _ids(client, q="COMPAGNO") == [b["id"]]


async def test_author_login_and_name(client, users, new_post):
    mine = await new_post()
    client.auth_ctx.current = users["bob"]
    theirs = await new_post()
    assert await _ids(client, q="alice") == [mine["id"]]
    assert await _ids(client, q="Bob") == [theirs["id"]]


async def test_comments_match_once(client, new_post):
    hit = await new_post()
    await new_post()
    for text in ("parola magica", "ancora magica"):
        await client.post(f"/posts/{hit['id']}/comments", json={"content": text})
    assert await _ids(client, q="magica") == [hit["id"]]


async def test_short_queries_and_literal_wildcards(client, new_post):
    await new_post()
    await new_post()
    assert len(await _ids(client, q="u")) == 2
    assert await _ids(client, q="%%") == []
    assert await _ids(client, q="_n") == []
    assert (await client.get("/posts", params={"q": "x" * 65})).status_code == 422
