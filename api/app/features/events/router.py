"""Campus events: the feed, who is coming, and signing up."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response

from ...core.deps import SessionDep, SettingsDep, per_app
from ...integrations.intra42.errors import (
    IntraApiError,
    IntraAuthRequired,
    IntraUnavailableError,
)
from ...integrations.intra42.events import IntraEvents
from ..auth.deps import CurrentUser, LimitWrites
from ..realtime.service import manager
from . import service
from .schemas import EventAttendee, EventOut, InterestState, Registrations

router = APIRouter(prefix="/events", tags=["events"])

_FEED_DOWN = "Aò, 'nte impanicà! Gli eventi non so' disponibili proprio mo'."


Provider = Annotated[IntraEvents, Depends(per_app(IntraEvents))]


def _private_cache(response: Response, settings: SettingsDep) -> None:
    """Per-student data: cacheable by the browser only."""
    response.headers["Cache-Control"] = f"private, max-age={settings.http_cache_seconds}"


@router.get("", response_model=list[EventOut], dependencies=[Depends(_private_cache)])
async def list_events(
    session: SessionDep, user: CurrentUser, provider: Provider
) -> list[EventOut]:
    try:
        return await service.list_upcoming(session, provider, user)
    except IntraUnavailableError as exc:
        raise HTTPException(503, _FEED_DOWN) from exc


@router.get("/registrations", response_model=Registrations)
async def my_registrations(
    session: SessionDep, user: CurrentUser, provider: Provider
) -> Registrations:
    try:
        ids = await service.my_registrations(session, provider, user)
    except IntraUnavailableError as exc:
        raise HTTPException(503, _FEED_DOWN) from exc
    return Registrations(event_ids=ids)


@router.get(
    "/{event_id}/attendees",
    response_model=list[EventAttendee],
    dependencies=[Depends(_private_cache)],
)
async def list_attendees(
    session: SessionDep, user: CurrentUser, provider: Provider, event_id: int
) -> list[EventAttendee]:
    try:
        await provider.upcoming()  # cached; tells the two 503 messages apart
    except IntraUnavailableError as exc:
        raise HTTPException(503, _FEED_DOWN) from exc
    try:
        return await service.list_attendees(session, provider, event_id)
    except IntraUnavailableError as exc:
        raise HTTPException(
            503, "Nun riesco a legge chi è iscritto da 42, riprova tra poco."
        ) from exc


@router.post(
    "/{event_id}/interest",
    response_model=InterestState,
    dependencies=[Depends(LimitWrites)],
)
async def toggle_interest(
    session: SessionDep,
    settings: SettingsDep,
    user: CurrentUser,
    provider: Provider,
    event_id: int,
) -> InterestState:
    try:
        state = await service.toggle_interest(session, settings, provider, user, event_id)
    except IntraUnavailableError as exc:
        raise HTTPException(503, _FEED_DOWN) from exc
    except IntraAuthRequired as exc:
        raise HTTPException(
            409, "Ri-accedi con 42 pe' iscriverti all'evento (serve il permesso 'profile')."
        ) from exc
    except IntraApiError as exc:
        raise HTTPException(502, str(exc) or "42 non ha accettato l'operazione.") from exc
    await manager.broadcast(
        "event.interest", {"event_id": event_id, "interest_count": state.interest_count}
    )
    return state
