"""Attendance polls: seats, joining and attendees."""

from __future__ import annotations

import pytest


@pytest.fixture
def poll(new_post):
    async def _create(**overrides):
        fields = {"post_type": "poll", "participate": False, "category": "evento_casuale"}
        return await new_post(**(fields | overrides))

    return _create


async def test_author_joins_by_default(client):
    body = {"title": "t", "category": "off_topic", "post_type": "poll"}
    post = (await client.post("/posts", json=body)).json()
    assert (post["rsvp_count"], post["joined_by_me"]) == (1, True)


async def test_cerco_team_needs_one_to_three_seats(client):
    body = {"title": "t", "category": "cerco_team", "post_type": "poll"}
    for seats, status in ((None, 422), (4, 422), (2, 201)):
        response = await client.post("/posts", json=body | {"max_participants": seats})
        assert response.status_code == status


async def test_join_leave_and_full(client, users, poll):
    post = await poll(max_participants=1)
    url = f"/posts/{post['id']}/rsvp"
    full = {"joined": True, "rsvp_count": 1, "rsvp_full": True}
    assert (await client.post(url)).json() == full
    client.auth_ctx.current = users["bob"]
    assert (await client.post(url)).status_code == 409
    client.auth_ctx.current = users["alice"]
    assert (await client.post(url)).json() == {"joined": False, "rsvp_count": 0,
                                               "rsvp_full": False}


async def test_attendees(client, users, poll):
    post = await poll(poll_public=True)
    for login in ("alice", "bob"):
        client.auth_ctx.current = users[login]
        await client.post(f"/posts/{post['id']}/rsvp")
    people = (await client.get(f"/posts/{post['id']}/attendees")).json()
    assert {p["login"] for p in people} == {"alice", "bob"}


async def test_private_attendees_only_for_the_author(client, users, poll):
    post = await poll()
    assert post["poll_public"] is False
    url = f"/posts/{post['id']}/attendees"
    client.auth_ctx.current = users["bob"]
    assert (await client.get(url)).status_code == 403
    client.auth_ctx.current = users["alice"]
    assert (await client.get(url)).status_code == 200


async def test_editing_seats(client, users, poll):
    post = await poll(max_participants=5)
    url = f"/posts/{post['id']}"
    for login in ("bob", "alice"):
        client.auth_ctx.current = users[login]
        await client.post(f"{url}/rsvp")
    assert (await client.patch(url, json={"max_participants": 1})).status_code == 409
    assert (await client.patch(url, json={"max_participants": 8})).json()["max_participants"] == 8
    assert (await client.patch(url, json={"max_participants": None})).json()[
        "max_participants"
    ] is None
    # Unlimited seats don't fit "cerco team".
    assert (await client.patch(url, json={"category": "cerco_team"})).status_code == 409


async def test_plain_posts_have_no_seats(client, new_post):
    post = await new_post()
    assert (await client.post(f"/posts/{post['id']}/rsvp")).status_code == 409
    response = await client.patch(f"/posts/{post['id']}", json={"max_participants": 5})
    assert response.status_code == 409
    filtered = await client.get("/posts", params={"post_type": "poll"})
    assert filtered.json()["items"] == []
