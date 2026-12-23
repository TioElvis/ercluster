from __future__ import annotations

import pytest
from httpx import Response

from app.integrations.intra42.errors import IntraUnavailableError
from app.integrations.intra42.events import IntraEvents

from .conftest import API


def _event(event_id, begin_at, **extra):
    return {"id": event_id, "name": f"e{event_id}", "begin_at": begin_at, **extra}


async def test_upcoming_is_filtered_sorted_and_cached(intra, settings):
    route = intra.get(url__startswith=f"{API}/v2/campus/61/events").mock(
        return_value=Response(200, json=[
            _event(1, "2099-02-01T10:00:00Z"),
            _event(2, "2000-01-01T10:00:00Z"),
            _event(3, "2099-01-01T10:00:00Z", kind="extern", nbr_subscribers=4),
        ])
    )
    events = IntraEvents(settings)
    first = await events.upcoming()
    assert [(e.id, e.internal) for e in first] == [(3, False), (1, True)]
    assert await events.upcoming() is first
    assert route.call_count == 1


async def test_upstream_failure(intra, settings):
    intra.get(url__startswith=f"{API}/v2/campus/61/events").mock(return_value=Response(403))
    with pytest.raises(IntraUnavailableError):
        await IntraEvents(settings).upcoming()


async def test_registrations(intra, settings):
    intra.get(url__startswith=f"{API}/v2/users/alice/events_users").mock(
        return_value=Response(200, json=[{"id": 9, "event_id": 1}])
    )
    events = IntraEvents(settings)
    assert await events.registrations("alice", [1, 2]) == {1: 9}
    assert await events.registrations("alice", []) == {}
    assert await events.registrations("../me", [1]) is None


async def test_attendees_sorted_cached_and_invalidated(intra, settings):
    route = intra.get(url__startswith=f"{API}/v2/events/1/users").mock(
        return_value=Response(200, json=[{"login": "zed"}, {"login": "bob", "displayname": "Bob"}])
    )
    events = IntraEvents(settings)
    assert [p.login for p in await events.attendees(1)] == ["bob", "zed"]
    await events.attendees(1)
    events.invalidate_attendees(1)
    await events.attendees(1)
    assert route.call_count == 2
