"""The 42 snapshot: read from the database at once, rebuilt behind the scenes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import Settings
from ...core.database import get_sessionmaker
from ...integrations.intra42.stats import IntraStats, StatsSnapshot
from .models import StatsCache

_NAME = "students"
_FIELDS = ("wallet", "cluster", "level", "correction")


async def current(
    session: AsyncSession, settings: Settings, intra: IntraStats, logins: list[str]
) -> StatsSnapshot | None:
    """The saved snapshot (None before the first one). A missing or old one
    starts a rebuild, which nobody waits for."""
    row = await session.get(StatsCache, _NAME)
    snapshot = None
    if row is not None:
        fetched_at = row.fetched_at
        if fetched_at.tzinfo is None:  # SQLite drops the zone
            fetched_at = fetched_at.replace(tzinfo=timezone.utc)
        snapshot = StatsSnapshot(
            **{name: row.data.get(name, {}) for name in _FIELDS}, updated_at=fetched_at
        )
    age_limit = timedelta(seconds=settings.stats_refresh_seconds)
    if snapshot is None or datetime.now(timezone.utc) - snapshot.updated_at >= age_limit:
        intra.refresh_in_background(logins, _save)
    return snapshot


async def _save(snapshot: StatsSnapshot) -> None:
    async with get_sessionmaker()() as session:  # outlives the request
        await session.merge(
            StatsCache(
                name=_NAME,
                data={name: getattr(snapshot, name) for name in _FIELDS},
                fetched_at=snapshot.updated_at,
            )
        )
        await session.commit()
