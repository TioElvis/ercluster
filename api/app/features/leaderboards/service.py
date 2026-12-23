"""Rankings of the students: from the board, and from a snapshot of 42."""

from __future__ import annotations

from collections.abc import Mapping
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import Settings
from ...integrations.intra42.stats import IntraStats
from ..follows import service as follows
from ..posts import activity
from ..users import service as users
from ..users.models import User
from . import snapshot as saved
from .schemas import Standing, StatRow, StatsOut

TOP_N = 10


def rank(values: Mapping[str, float], students: dict[str, User]) -> list[StatRow]:
    """Known students with a positive value, best first (ties: login)."""
    ordered = sorted(
        ((login, v) for login, v in values.items() if v > 0 and login in students),
        key=lambda item: (-item[1], item[0]),
    )
    return [
        StatRow(
            login=login,
            display_name=students[login].display_name,
            avatar_url=students[login].avatar_url,
            value=value,
        )
        for login, value in ordered
    ]


async def _rank_counts(session: AsyncSession, counts: dict[UUID, int]) -> list[StatRow]:
    found = {u.id: u for u in await users.by_ids(session, list(counts))}
    students = {u.login: u for u in found.values()}
    return rank({u.login: counts[i] for i, u in found.items()}, students)


async def build(
    session: AsyncSession, settings: Settings, intra: IntraStats, me: str
) -> StatsOut:
    """Top lists, plus the places of everyone shown and of ``me``."""
    rankings = {
        "followers": await _rank_counts(session, await follows.follower_counts(session)),
        "daje": await _rank_counts(session, await activity.daje_by_author(session)),
        "posts": await _rank_counts(session, await activity.posts_by_author(session)),
        "comments": await _rank_counts(session, await activity.comments_by_author(session)),
    }
    recent = await users.recently_updated(session, settings.stats_max_users)
    students = {u.login: u for u in recent}
    snapshot = await saved.current(session, settings, intra, list(students))
    if snapshot is not None:
        for name in ("wallet", "cluster", "level", "correction"):
            rankings[name] = rank(getattr(snapshot, name), students)

    tops = {name: rows[:TOP_N] for name, rows in rankings.items()}
    shown = {me} | {row.login for rows in tops.values() for row in rows}
    standings: dict[str, dict[str, Standing]] = {}
    for name, rows in rankings.items():
        for place, row in enumerate(rows, start=1):
            if row.login in shown:
                standings.setdefault(row.login, {})[name] = Standing(
                    rank=place, value=row.value
                )
    return StatsOut(
        **tops,
        standings=standings,
        ranked={name: len(rows) for name, rows in rankings.items()},
        intra_ready=snapshot is not None,
        intra_updated_at=snapshot.updated_at if snapshot else None,
    )
