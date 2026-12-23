"""Simultaneous requests. Only on PostgreSQL: SQLite ignores row locks."""

from __future__ import annotations

import asyncio

import pytest
from sqlalchemy import func, select

from app.core.database import get_sessionmaker
from app.core.errors import ConflictError
from app.features.posts import polls
from app.registry import PollOption, PollVote, Post, PostLike, PostRSVP, User
from app.features.posts import service
from tests.conftest import POSTGRES_URL

pytestmark = pytest.mark.skipif(not POSTGRES_URL, reason="needs TEST_DATABASE_URL")

STUDENTS = 10
ROUNDS = 10


async def _add(*rows):
    async with get_sessionmaker()() as session:
        session.add_all(rows)
        await session.commit()
    return rows


async def _call(function, **kwargs):
    """One request: its own session, like the API."""
    async with get_sessionmaker()() as session:
        return await function(session, **kwargs)


async def _count(model, *where) -> int:
    async with get_sessionmaker()() as session:
        return await session.scalar(select(func.count()).select_from(model).where(*where))


async def test_one_seat_is_never_taken_twice(engine):
    students = await _add(*(User(login=f"s{i}") for i in range(STUDENTS)))
    for _ in range(ROUNDS):
        (post,) = await _add(
            Post(author_id=students[0].id, content="", category="studio",
                 post_type="poll", max_participants=1)
        )
        results = await asyncio.gather(
            *(_call(polls.toggle_rsvp, post_id=post.id, user_id=s.id) for s in students),
            return_exceptions=True,
        )
        refused = [r for r in results if isinstance(r, ConflictError)]
        assert len(refused) == STUDENTS - 1
        assert await _count(PostRSVP, PostRSVP.post_id == post.id) == 1


async def test_single_choice_keeps_one_vote(engine):
    (student,) = await _add(User(login="s"))
    for _ in range(ROUNDS):
        (post,) = await _add(
            Post(author_id=student.id, content="", category="studio",
                 post_type="poll", poll_mode="options")
        )
        options = await _add(
            *(PollOption(post_id=post.id, text=f"o{i}", position=i) for i in range(5))
        )
        await asyncio.gather(
            *(_call(polls.vote, post_id=post.id, user_id=student.id, option_id=o.id)
              for o in options)
        )
        ids = [o.id for o in options]
        assert await _count(PollVote, PollVote.option_id.in_(ids)) == 1


async def test_a_doubled_like_is_one_like(engine):
    (student,) = await _add(User(login="s"))
    for _ in range(ROUNDS):
        (post,) = await _add(Post(author_id=student.id, content="", category="studio"))
        await asyncio.gather(
            *(_call(service.toggle_like, post_id=post.id, user_id=student.id) for _ in range(2))
        )
        assert await _count(PostLike, PostLike.post_id == post.id) <= 1
