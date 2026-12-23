"""Options polls."""

from __future__ import annotations

import uuid

import pytest


@pytest.fixture
def options_poll(new_post):
    async def _create(**overrides):
        post = await new_post(
            post_type="poll", poll_mode="options", options=["A", "B", "a "], **overrides
        )
        return post, {o["text"]: o["id"] for o in post["poll_options"]}

    return _create


async def _vote(client, post, option_id) -> dict:
    response = await client.post(f"/posts/{post['id']}/poll/vote", json={"option_id": option_id})
    return {o["id"]: (o["vote_count"], o["voted_by_me"]) for o in response.json()["options"]}


async def test_options_are_cleaned_and_listed(client, options_poll):
    post, ids = await options_poll()
    assert list(ids) == ["A", "B"]
    assert post["rsvp_count"] == 0
    (listed,) = (await client.get("/posts")).json()["items"]
    assert [o["vote_count"] for o in listed["poll_options"]] == [0, 0]


async def test_single_choice_switches_and_toggles(client, options_poll):
    post, ids = await options_poll()
    assert (await _vote(client, post, ids["A"]))[ids["A"]] == (1, True)
    switched = await _vote(client, post, ids["B"])
    assert (switched[ids["A"]], switched[ids["B"]]) == ((0, False), (1, True))
    assert (await _vote(client, post, ids["B"]))[ids["B"]] == (0, False)


async def test_multiple_choice(client, options_poll):
    post, ids = await options_poll(poll_multi=True)
    await _vote(client, post, ids["A"])
    assert set((await _vote(client, post, ids["B"])).values()) == {(1, True)}


async def test_needs_two_options(client):
    body = {"title": "t", "category": "off_topic", "post_type": "poll",
            "poll_mode": "options", "options": ["solo", "SOLO"]}
    assert (await client.post("/posts", json=body)).status_code == 422


async def test_wrong_kind_of_post(client, new_post, options_poll):
    plain = await new_post()
    body = {"option_id": str(uuid.uuid4())}
    assert (await client.post(f"/posts/{plain['id']}/poll/vote", json=body)).status_code == 409
    post, _ = await options_poll()
    assert (await client.post(f"/posts/{post['id']}/rsvp")).status_code == 409
    other, ids = await options_poll()
    response = await client.post(f"/posts/{post['id']}/poll/vote", json={"option_id": ids["A"]})
    assert response.status_code == 404


async def test_options_poll_in_cerco_team_can_be_edited(client, options_poll):
    post, _ = await options_poll(category="cerco_team")
    url = f"/posts/{post['id']}"
    assert (await client.patch(url, json={"title": "Nuovo"})).status_code == 200
    assert (await client.patch(url, json={"max_participants": 2})).status_code == 409
    assert (await client.delete(url)).status_code == 204
