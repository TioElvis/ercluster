"""Attendance ("Ci sto!") and options polls.

Joining and voting lock the post row, so concurrent requests can't exceed the
seats or cast two votes in a single-choice poll.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ...core.errors import ConflictError, ForbiddenError, NotFoundError
from ..users.models import User
from ..users.schemas import UserPublic
from .models import PollMode, PollOption, PollVote, Post, PostCategory, PostRSVP, PostType
from .schemas import TEAM_MAX, PollOptionOut, PollState, PostOut, RsvpState


async def _votes(
    session: AsyncSession, option_ids: list[UUID], viewer_id: UUID
) -> tuple[dict[UUID, int], set[UUID]]:
    """Vote count per option and the options the viewer voted."""
    if not option_ids:
        return {}, set()
    counts = await session.execute(
        select(PollVote.option_id, func.count())
        .where(PollVote.option_id.in_(option_ids))
        .group_by(PollVote.option_id)
    )
    mine = await session.scalars(
        select(PollVote.option_id).where(
            PollVote.option_id.in_(option_ids), PollVote.user_id == viewer_id
        )
    )
    return dict(counts.all()), set(mine)


def _fill(options: list[PollOptionOut], counts: dict[UUID, int], mine: set[UUID]) -> None:
    for option in options:
        option.vote_count = counts.get(option.id, 0)
        option.voted_by_me = option.id in mine


async def attach_votes(session: AsyncSession, posts: list[PostOut], viewer_id: UUID) -> None:
    """Fill the vote figures of every option (two queries for a whole page)."""
    options = [option for post in posts for option in post.poll_options]
    counts, mine = await _votes(session, [o.id for o in options], viewer_id)
    _fill(options, counts, mine)


async def _locked_poll(session: AsyncSession, post_id: UUID, mode: PollMode) -> Post:
    post = await session.get(Post, post_id, with_for_update=True)
    if post is None:
        raise NotFoundError("Post non trovato.")
    if post.post_type is not PostType.POLL or post.poll_mode is not mode:
        raise ConflictError("Questo post non è un sondaggio di questo tipo.")
    return post


async def _attendance(session: AsyncSession, post_id: UUID) -> int:
    total = await session.scalar(
        select(func.count()).select_from(PostRSVP).where(PostRSVP.post_id == post_id)
    )
    return int(total or 0)


async def apply_capacity(session: AsyncSession, post: Post, changes: dict) -> None:
    """Check and apply a capacity edit (also when only the category changes)."""
    requested = "max_participants" in changes
    if post.post_type is not PostType.POLL or post.poll_mode is not PollMode.ATTENDANCE:
        if requested and changes["max_participants"] is not None:
            raise ConflictError("Solo i sondaggi con presenze hanno i posti.")
        return
    seats = changes["max_participants"] if requested else post.max_participants
    if post.category is PostCategory.CERCO_TEAM and (seats is None or seats > TEAM_MAX):
        raise ConflictError(f"'Cerco team' vuole da 1 a {TEAM_MAX} partecipanti.")
    if seats is not None:
        current = await _attendance(session, post.id)
        if seats < current:
            raise ConflictError(
                f"Ci stanno già {current} iscritti: nun poi mette un tetto più basso."
            )
    post.max_participants = seats


async def toggle_rsvp(session: AsyncSession, *, post_id: UUID, user_id: UUID) -> RsvpState:
    post = await _locked_poll(session, post_id, PollMode.ATTENDANCE)
    rsvp = await session.get(PostRSVP, (user_id, post_id))
    count = await _attendance(session, post_id)
    joined = rsvp is None
    if rsvp is None:
        if post.max_participants is not None and count >= post.max_participants:
            raise ConflictError("Sondaggio al completo")
        session.add(PostRSVP(post_id=post_id, user_id=user_id))
    else:
        await session.delete(rsvp)
    count += 1 if joined else -1
    full = post.max_participants is not None and count >= post.max_participants
    await session.commit()
    return RsvpState(joined=joined, rsvp_count=count, rsvp_full=full)


def _check_can_see_names(post: Post, viewer_id: UUID) -> None:
    if post.poll_public is None:
        allowed = post.poll_mode is PollMode.ATTENDANCE
    else:
        allowed = post.poll_public or post.author_id == viewer_id
    if not allowed:
        raise ForbiddenError("I nomi di questo sondaggio non sono visibili.")


async def list_attendees(
    session: AsyncSession, *, post_id: UUID, viewer_id: UUID
) -> list[UserPublic]:
    post = await session.get(Post, post_id)
    if post is None:
        raise NotFoundError("Post non trovato.")
    _check_can_see_names(post, viewer_id)
    rsvps = await session.scalars(
        select(PostRSVP)
        .options(selectinload(PostRSVP.user))
        .where(PostRSVP.post_id == post_id)
        .order_by(PostRSVP.created_at)
    )
    return [UserPublic.model_validate(r.user) for r in rsvps]


async def list_voters(
    session: AsyncSession, *, post_id: UUID, option_id: UUID, viewer_id: UUID
) -> list[UserPublic]:
    post = await session.get(Post, post_id)
    option = await session.get(PollOption, option_id)
    if post is None or option is None or option.post_id != post_id:
        raise NotFoundError("Opzione non trovata")
    _check_can_see_names(post, viewer_id)
    voters = await session.scalars(
        select(User)
        .join(PollVote, PollVote.user_id == User.id)
        .where(PollVote.option_id == option_id)
        .order_by(PollVote.created_at)
    )
    return [UserPublic.model_validate(u) for u in voters]


async def vote(
    session: AsyncSession, *, post_id: UUID, user_id: UUID, option_id: UUID
) -> PollState:
    """Toggle a vote; in a single-choice poll it replaces the previous one."""
    post = await _locked_poll(session, post_id, PollMode.OPTIONS)
    option = await session.get(PollOption, option_id)
    if option is None or option.post_id != post_id:
        raise NotFoundError("Opzione non trovata")
    existing = await session.get(PollVote, (option_id, user_id))
    if existing is not None:
        await session.delete(existing)
    else:
        if not post.poll_multi:
            siblings = select(PollOption.id).where(PollOption.post_id == post_id)
            await session.execute(
                delete(PollVote).where(
                    PollVote.user_id == user_id, PollVote.option_id.in_(siblings)
                )
            )
        session.add(PollVote(option_id=option_id, user_id=user_id))
    await session.commit()

    rows = await session.scalars(
        select(PollOption).where(PollOption.post_id == post_id).order_by(PollOption.position)
    )
    options = [PollOptionOut.model_validate(o) for o in rows]
    counts, mine = await _votes(session, [o.id for o in options], user_id)
    _fill(options, counts, mine)
    return PollState(post_id=post_id, options=options)
