"""Official campus events. Cached in-process to spare the 42 hourly quota."""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone

from intra42 import Event
from intra42.exceptions import FortyTwoAPIError

from ...core.config import Settings
from .client import LOGIN_RE, app_client
from .errors import IntraUnavailableError
from .parsing import event_is_internal
from .types import IntraEvent, Person

_FAR_FUTURE = datetime.max.replace(tzinfo=timezone.utc)

# Attendee lists: 100 per page, at most 5 pages (500 names) per event.
_ATTENDEES_PAGE = 100
_ATTENDEES_MAX_PAGES = 5
_ATTENDEE_CACHE_MAX = 64


def _to_event(event: Event) -> IntraEvent:
    return IntraEvent(
        id=event.id,
        name=event.name,
        description=event.description,
        location=event.location,
        kind=event.kind,
        begin_at=event.begin_at,
        end_at=event.end_at,
        max_people=event.max_people,
        nbr_subscribers=event.nbr_subscribers,
        internal=event_is_internal(event.kind, event.location),
    )


def _not_started(event: Event, now: float) -> bool:
    """Undated events fall back to the end date."""
    if event.begin_at is not None:
        return event.begin_at.timestamp() >= now
    return event.end_at is None or event.end_at.timestamp() >= now


class IntraEvents:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._cache: tuple[float, list[IntraEvent]] | None = None
        self._lock = asyncio.Lock()
        self._attendees: dict[int, tuple[float, list[Person]]] = {}

    def _fresh(self, fetched_at: float) -> bool:
        return time.monotonic() - fetched_at < self._settings.events_cache_ttl

    async def upcoming(self) -> list[IntraEvent]:
        """Events not started yet, soonest first (one refresh at a time)."""
        if self._cache and self._fresh(self._cache[0]):
            return self._cache[1]
        async with self._lock:
            if self._cache and self._fresh(self._cache[0]):
                return self._cache[1]
            events = await self._fetch()
            self._cache = (time.monotonic(), events)
            return events

    async def _fetch(self) -> list[IntraEvent]:
        campus_id = self._settings.forty_two_campus_id
        try:
            async with app_client(self._settings) as client:
                raw = await client.campuses.events(campus_id).sort("begin_at").all()
        except FortyTwoAPIError as exc:
            raise IntraUnavailableError("Couldn't fetch events from 42") from exc
        now = time.time()
        events = [_to_event(e) for e in raw if _not_started(e, now)]
        events.sort(key=lambda e: (e.begin_at is None, e.begin_at or _FAR_FUTURE))
        return events

    async def registrations(self, login: str, event_ids: list[int]) -> dict[int, int] | None:
        """``{event_id: events_user_id}`` of the student's sign-ups according to
        42 (the source of truth), or None if it couldn't be read."""
        if not event_ids:
            return {}
        if not LOGIN_RE.fullmatch(login):
            return None
        params = {"filter[event_id]": ",".join(map(str, event_ids)), "page[size]": "100"}
        try:
            async with app_client(self._settings) as client:
                response = await client.request(
                    "GET", f"/users/{login}/events_users", params=params
                )
                rows = response.json()
        except FortyTwoAPIError:
            return None
        if not isinstance(rows, list):
            return {}
        return {
            r["event_id"]: r["id"]
            for r in rows
            if isinstance(r.get("event_id"), int) and isinstance(r.get("id"), int)
        }

    async def attendees(self, event_id: int) -> list[Person]:
        """Everyone signed up on 42, sorted by name."""
        hit = self._attendees.get(event_id)
        if hit and self._fresh(hit[0]):
            return hit[1]
        fetched_at = time.monotonic()
        people: list[Person] = []
        try:
            async with app_client(self._settings) as client:
                for page in range(1, _ATTENDEES_MAX_PAGES + 1):
                    response = await client.request(
                        "GET",
                        f"/events/{event_id}/users",
                        params={"page[size]": str(_ATTENDEES_PAGE), "page[number]": str(page)},
                    )
                    rows = response.json()
                    if not isinstance(rows, list):
                        break
                    people += [
                        Person(u["login"], u.get("displayname") or u.get("usual_full_name"))
                        for u in rows
                        if isinstance(u, dict) and isinstance(u.get("login"), str) and u["login"]
                    ]
                    if len(rows) < _ATTENDEES_PAGE:
                        break
        except FortyTwoAPIError as exc:
            raise IntraUnavailableError("Couldn't fetch attendees from 42") from exc
        people.sort(key=lambda p: (p.display_name or p.login).lower())
        if len(self._attendees) >= _ATTENDEE_CACHE_MAX:
            self._attendees.pop(next(iter(self._attendees)))
        self._attendees[event_id] = (fetched_at, people)
        return people

    def invalidate_attendees(self, event_id: int) -> None:
        self._attendees.pop(event_id, None)

    async def subscriber_count(self, event_id: int) -> int | None:
        """A fresh count for one event (bypasses the list cache), or None."""
        try:
            async with app_client(self._settings) as client:
                event = await client.events.get(event_id)
        except FortyTwoAPIError:
            return None
        return int(event.nbr_subscribers or 0)
