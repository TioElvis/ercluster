"""The events routes, with 42 mocked."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
import respx
from httpx import Response

from app.core import crypto
from app.core.database import get_sessionmaker
from app.features.events.models import EventInterest
from app.features.realtime.service import manager
from app.registry import User

API = "https://api.intra.42.fr"
EVENT = 1
FEED = [
    {
        "id": EVENT,
        "name": "Hackathon Romano",
        "kind": "hackathon",
        "location": "Cluster 1",
        "begin_at": "2999-01-01T10:00:00Z",
        "nbr_subscribers": 10,
    },
    {"id": 2, "name": "Passato", "begin_at": "2000-01-01T10:00:00Z"},
]


@pytest.fixture
def intra():
    """42 with the feed, no sign-ups for alice and a count of 11 for the event."""
    with respx.mock(assert_all_called=False) as mock:
        mock.post(f"{API}/oauth/token").respond(
            200, json={"access_token": "app", "expires_in": 7200}
        )
        mock.get(url__startswith=f"{API}/v2/campus/61/events", name="feed").respond(
            200, json=FEED
        )
        mock.get(url__startswith=f"{API}/v2/users/alice/events_users", name="mine").respond(
            200, json=[]
        )
        mock.get(f"{API}/v2/me", name="me").respond(200, json={"id": 4242, "login": "alice"})
        mock.get(url__regex=rf"/v2/events/{EVENT}(\?.*)?$", name="one").respond(
            200, json={"id": EVENT, "nbr_subscribers": 11}
        )
        mock.post(f"{API}/v2/events_users", name="subscribe").respond(
            201, json={"id": 999, "event_id": EVENT}
        )
        mock.delete(f"{API}/v2/events_users/999", name="unsubscribe").respond(204)
        yield mock


@pytest.fixture
def sent(monkeypatch):
    messages = []

    async def _broadcast(kind, data):
        messages.append((kind, data))

    monkeypatch.setattr(manager, "broadcast", _broadcast)
    return messages


async def _give_token(user):
    async with get_sessionmaker()() as session:
        row = await session.get(User, user.id)
        row.intra_access_token_enc = crypto.encrypt("user-token")
        row.intra_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        await session.commit()


async def _row(user, event_id=EVENT):
    async with get_sessionmaker()() as session:
        return await session.get(EventInterest, (user.id, event_id))


async def _add_row(user, event_id=EVENT, events_user_id=999):
    async with get_sessionmaker()() as session:
        session.add(
            EventInterest(
                user_id=user.id, event_id=event_id, intra_events_user_id=events_user_id
            )
        )
        await session.commit()


@pytest.mark.parametrize(
    "method,url",
    [("GET", "/events"), ("GET", "/events/registrations"), ("GET", "/events/1/attendees"), ("POST", "/events/1/interest")],
)
async def test_requires_login(anon, method, url):
    assert (await anon.request(method, url)).status_code == 401


async def test_feed(client, intra):
    response = await client.get("/events")
    assert response.status_code == 200
    assert response.headers["cache-control"].startswith("private")
    [event] = response.json()
    assert (event["id"], event["internal"], event["interested"]) == (EVENT, True, False)
    assert event["interest_count"] == 10
    await client.get("/events")
    assert intra["feed"].call_count == 1


async def test_feed_unavailable(client, intra):
    intra["feed"].respond(403)
    assert (await client.get("/events")).status_code == 503
    assert (await client.get("/events/1/attendees")).status_code == 503
    assert (await client.post("/events/1/interest")).status_code == 503


async def _mine(client) -> list[int]:
    return (await client.get("/events/registrations")).json()["event_ids"]


async def test_feed_does_not_wait_for_42_sign_ups(client, users, intra):
    await _add_row(users["alice"])
    assert (await client.get("/events")).json()[0]["interested"] is True
    assert not intra["mine"].called


async def test_registrations_follow_42(client, users, intra):
    intra["mine"].respond(200, json=[{"id": 77, "event_id": EVENT}])
    assert await _mine(client) == [EVENT]
    assert (await _row(users["alice"])).intra_events_user_id == 77

    intra["mine"].respond(200, json=[])  # cancelled on the Intra
    await _add_row(users["alice"], event_id=50)  # not in the feed: left alone
    assert await _mine(client) == []
    assert await _row(users["alice"]) is None
    assert await _row(users["alice"], 50) is not None


async def test_registrations_keep_the_mirror_when_42_cannot_say(client, users, intra):
    await _add_row(users["alice"])
    intra["mine"].respond(500)
    assert await _mine(client) == [EVENT]


async def test_sign_up_and_cancel(client, users, intra, sent):
    await _give_token(users["alice"])
    joined = await client.post("/events/1/interest")
    assert joined.json() == {"interested": True, "interest_count": 11}
    assert b"4242" in intra["subscribe"].calls[0].request.content
    assert (await _row(users["alice"])).intra_events_user_id == 999

    left = await client.post("/events/1/interest")
    assert left.json()["interested"] is False
    assert intra["unsubscribe"].called
    assert await _row(users["alice"]) is None
    assert sent == [("event.interest", {"event_id": 1, "interest_count": 11})] * 2


async def test_double_sign_up_is_not_an_error(client, users, intra, sent):
    """The other request of a double click saves the row while 42 answers this one."""
    await _give_token(users["alice"])

    async def _other_request_wins(request):
        await _add_row(users["alice"])
        return Response(201, json={"id": 999, "event_id": EVENT})

    intra["subscribe"].mock(side_effect=_other_request_wins)
    response = await client.post("/events/1/interest")
    assert response.status_code == 200 and response.json()["interested"] is True
    assert await _row(users["alice"]) is not None


async def test_local_count_when_42_cannot_count(client, users, intra, sent):
    await _give_token(users["alice"])
    await _add_row(users["bob"], events_user_id=1)
    intra["one"].respond(500)
    response = await client.post("/events/1/interest")
    assert response.json() == {"interested": True, "interest_count": 2}


async def test_sign_up_needs_a_42_token(client, users, intra, sent):
    assert (await client.post("/events/1/interest")).status_code == 409
    assert await _row(users["alice"]) is None and sent == []


async def test_42_refusal_changes_nothing(client, users, intra, sent):
    await _give_token(users["alice"])
    intra["subscribe"].respond(500)
    assert (await client.post("/events/1/interest")).status_code == 502
    assert await _row(users["alice"]) is None

    await _add_row(users["alice"])
    intra["unsubscribe"].respond(500)
    assert (await client.post("/events/1/interest")).status_code == 502
    assert await _row(users["alice"]) is not None
    assert sent == []


async def test_unknown_event(client, intra):
    for response in (
        await client.post("/events/2/interest"),  # past events are not in the feed
        await client.get("/events/999/attendees"),
    ):
        assert response.status_code == 404
        assert response.json()["detail"] == "Evento non trovato."
    assert not intra["subscribe"].called


async def test_attendees_with_funny_pictures_only(client, users, intra):
    async with get_sessionmaker()() as session:
        (await session.get(User, users["bob"].id)).funny_avatar_url = "https://fun/bob.svg"
        await session.commit()
    intra.get(url__startswith=f"{API}/v2/events/{EVENT}/users").respond(
        200,
        json=[
            {"login": "zed", "usual_full_name": "Zed Z", "image": {"link": "https://x/z.jpg"}},
            {"login": "bob", "displayname": "Bob B"},
            {"id": 5},
        ],
    )
    response = await client.get("/events/1/attendees")
    assert response.json() == [
        {"login": "bob", "display_name": "Bob B", "avatar_url": "https://fun/bob.svg"},
        {"login": "zed", "display_name": "Zed Z", "avatar_url": None},
    ]


async def test_attendees_unavailable(client, intra):
    intra.get(url__startswith=f"{API}/v2/events/{EVENT}/users").respond(403)
    assert (await client.get("/events/1/attendees")).status_code == 503
