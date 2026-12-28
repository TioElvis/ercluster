"""Attendance and poll votes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from ...core.deps import SessionDep
from ..auth.deps import CurrentUser, LimitWrites
from ..users.schemas import UserPublic
from . import broadcasts, polls
from .schemas import PollState, PollVoteIn, RsvpState

router = APIRouter(prefix="/posts", tags=["polls"])


@router.post("/{post_id}/rsvp", response_model=RsvpState, dependencies=[Depends(LimitWrites)])
async def toggle_rsvp(session: SessionDep, user: CurrentUser, post_id: UUID) -> RsvpState:
    state = await polls.toggle_rsvp(session, post_id=post_id, user_id=user.id)
    await broadcasts.rsvp_changed(post_id, state)
    return state


@router.get("/{post_id}/attendees", response_model=list[UserPublic])
async def list_attendees(
    session: SessionDep, user: CurrentUser, post_id: UUID
) -> list[UserPublic]:
    return await polls.list_attendees(session, post_id=post_id, viewer_id=user.id)


@router.get("/{post_id}/poll/options/{option_id}/voters", response_model=list[UserPublic])
async def list_voters(
    session: SessionDep, user: CurrentUser, post_id: UUID, option_id: UUID
) -> list[UserPublic]:
    return await polls.list_voters(
        session, post_id=post_id, option_id=option_id, viewer_id=user.id
    )


@router.post(
    "/{post_id}/poll/vote", response_model=PollState, dependencies=[Depends(LimitWrites)]
)
async def vote_poll(
    session: SessionDep, user: CurrentUser, post_id: UUID, data: PollVoteIn
) -> PollState:
    state = await polls.vote(
        session, post_id=post_id, user_id=user.id, option_id=data.option_id
    )
    await broadcasts.poll_voted(state)
    return state
