"""Official campus events and the student's sign-ups.

42 is the source of truth; ``event_interests`` mirrors the sign-ups so that
they can be shown (and cancelled) without reading 42 every time.
"""

from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import Settings
from ...core.errors import NotFoundError
from ...integrations.intra42 import user_actions
from ...integrations.intra42.events import IntraEvents
from ...integrations.intra42.types import IntraEvent
from ..users import service as users
from ..users.models import User
from .models import EventInterest
from .schemas import EventAttendee, EventOut, InterestState


async def list_upcoming(
    session: AsyncSession, provider: IntraEvents, user: User
) -> list[EventOut]:
    """Upcoming events with the sign-ups we already know about: never waits for
    42 to say which ones are the student's (see ``my_registrations``)."""
    feed = await provider.upcoming()
    mine = await _mirrored(session, user.id, [event.id for event in feed])
    return [
        EventOut.model_validate(event).model_copy(
            update={
                "interested": event.id in mine,
                "interest_count": event.nbr_subscribers or 0,
            }
        )
        for event in feed
    ]


async def my_registrations(
    session: AsyncSession, provider: IntraEvents, user: User
) -> list[int]:
    """The events in the feed the student is signed up to, checked on 42."""
    user_id, login = user.id, user.login
    ids = [event.id for event in await provider.upcoming()]
    registrations = await provider.registrations(login, ids)
    if registrations is not None:  # None: 42 couldn't say, keep what we have
        await reconcile(session, user_id, ids, registrations)
    return sorted(await _mirrored(session, user_id, ids))


async def _mirrored(session: AsyncSession, user_id, event_ids: list[int]) -> set[int]:
    return set(
        await session.scalars(
            select(EventInterest.event_id).where(
                EventInterest.user_id == user_id, EventInterest.event_id.in_(event_ids)
            )
        )
    )


async def reconcile(
    session: AsyncSession, user_id, event_ids: list[int], registrations: dict[int, int]
) -> None:
    """Make the mirror match 42's sign-ups, for the events in the feed only."""
    rows = await session.scalars(
        select(EventInterest).where(
            EventInterest.user_id == user_id, EventInterest.event_id.in_(event_ids)
        )
    )
    local = {row.event_id: row for row in rows}
    for event_id in event_ids:
        events_user_id = registrations.get(event_id)
        row = local.get(event_id)
        if events_user_id is None:
            if row is not None:
                await _forget(session, user_id, event_id)
        elif row is None:
            session.add(
                EventInterest(
                    user_id=user_id, event_id=event_id, intra_events_user_id=events_user_id
                )
            )
        else:
            row.intra_events_user_id = events_user_id
    try:
        await session.commit()
    except IntegrityError:  # another request of the same student got there first
        await session.rollback()


async def _require_listed(provider: IntraEvents, event_id: int) -> IntraEvent:
    """Only events in the feed can be read or joined."""
    for event in await provider.upcoming():
        if event.id == event_id:
            return event
    raise NotFoundError("Evento non trovato.")


async def list_attendees(
    session: AsyncSession, provider: IntraEvents, event_id: int
) -> list[EventAttendee]:
    """Who is signed up on 42, read live, with the pictures chosen here."""
    await _require_listed(provider, event_id)
    people = await provider.attendees(event_id)
    funny = await users.funny_avatars(session, [person.login for person in people])
    return [
        EventAttendee(
            login=person.login,
            display_name=person.display_name,
            avatar_url=funny.get(person.login),
        )
        for person in people
    ]


async def toggle_interest(
    session: AsyncSession,
    settings: Settings,
    provider: IntraEvents,
    user: User,
    event_id: int,
) -> InterestState:
    """Sign up or cancel on 42 first; the mirror changes only if 42 accepted."""
    await _require_listed(provider, event_id)
    user_id, login = user.id, user.login
    existing = await session.get(EventInterest, (user_id, event_id))
    if existing is None:
        token = await users.valid_access_token(session, settings, user)
        events_user_id = await user_actions.subscribe(token, login, event_id)
        session.add(
            EventInterest(
                user_id=user_id, event_id=event_id, intra_events_user_id=events_user_id
            )
        )
    else:
        if existing.intra_events_user_id is not None:
            token = await users.valid_access_token(session, settings, user)
            await user_actions.unsubscribe(token, existing.intra_events_user_id)
        await _forget(session, user_id, event_id)
    interested = existing is None
    try:
        await session.commit()
    except IntegrityError:  # double click: the other request saved the same sign-up
        await session.rollback()

    provider.invalidate_attendees(event_id)
    count = await provider.subscriber_count(event_id)
    if count is None:  # 42 is down: count the sign-ups we know about
        count = await session.scalar(
            select(func.count()).select_from(EventInterest).where(
                EventInterest.event_id == event_id
            )
        )
    return InterestState(interested=interested, interest_count=count or 0)


async def _forget(session: AsyncSession, user_id, event_id: int) -> None:
    """Delete the mirrored sign-up; a row already gone is fine (no commit)."""
    await session.execute(
        delete(EventInterest).where(
            EventInterest.user_id == user_id, EventInterest.event_id == event_id
        )
    )
