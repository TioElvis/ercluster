"""Every change is pushed live, without the author's personal flags."""

from __future__ import annotations

from app.features.realtime.service import manager


async def test_events_are_neutral(client, new_post, monkeypatch):
    events: list[tuple[str, dict]] = []

    async def record(event_type, data):
        events.append((event_type, data))

    monkeypatch.setattr(manager, "broadcast", record)
    post = await new_post(post_type="poll")
    url = f"/posts/{post['id']}"
    await client.post(f"{url}/like")
    comment = (await client.post(f"{url}/comments", json={"content": "c"})).json()
    await client.post(f"{url}/rsvp")
    await client.delete(f"/comments/{comment['id']}")
    await client.delete(url)

    assert [name for name, _ in events] == [
        "post.created", "post.like", "comment.created", "post.rsvp",
        "comment.deleted", "post.deleted",
    ]
    created, commented = events[0][1], events[2][1]
    assert (created["is_mine"], created["joined_by_me"], created["rsvp_count"]) == (False, False, 1)
    assert commented["comment"]["is_mine"] is False and commented["comment_count"] == 1
