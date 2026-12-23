"""Background-refreshed snapshot for the leaderboards.

Wallet, level, evaluation points and cluster time exist only on 42 and cost two
calls per student, so they are not fetched per page view but in the background.
The caller keeps the last good snapshot; a failed refresh returns nothing.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone

from intra42 import AsyncClient
from intra42.exceptions import FortyTwoAPIError

from ...core.config import Settings
from .client import LOGIN_RE, app_client, cluster_seconds
from .parsing import parse_cursus

logger = logging.getLogger("app.intra.stats")

_CONCURRENCY = 3


@dataclass(frozen=True)
class StatsSnapshot:
    wallet: dict[str, int] = field(default_factory=dict)
    cluster: dict[str, int] = field(default_factory=dict)  # seconds
    level: dict[str, float] = field(default_factory=dict)  # common core
    correction: dict[str, int] = field(default_factory=dict)  # evaluation points
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class IntraStats:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._task: asyncio.Task[None] | None = None

    def refresh_in_background(
        self, logins: list[str], save: Callable[[StatsSnapshot], Awaitable[None]]
    ) -> None:
        """Build a new snapshot and hand it to ``save``, one build at a time."""
        running = self._task is not None and not self._task.done()
        if not running and logins:
            self._task = asyncio.create_task(self._refresh(list(logins), save))

    async def _refresh(
        self, logins: list[str], save: Callable[[StatsSnapshot], Awaitable[None]]
    ) -> None:
        snapshot = await self.fetch(logins)
        if snapshot is None:
            return
        try:
            await save(snapshot)
        except Exception:  # noqa: BLE001 - a background job must never crash the app
            logger.warning("Couldn't save the stats snapshot", exc_info=True)

    async def fetch(self, logins: list[str]) -> StatsSnapshot | None:
        """A new snapshot, or None if 42 gave nothing."""
        snapshot = StatsSnapshot()
        succeeded = 0
        limit = asyncio.Semaphore(_CONCURRENCY)

        async def one(client: AsyncClient, login: str) -> None:
            nonlocal succeeded
            if not LOGIN_RE.fullmatch(login):
                return
            async with limit:
                try:
                    user = await client.users.get(login)
                    if user.wallet is not None:
                        snapshot.wallet[login] = int(user.wallet)
                    if user.correction_point is not None:
                        snapshot.correction[login] = int(user.correction_point)
                    level = parse_cursus(user.model_extra or {})[0]
                    if level is not None:
                        snapshot.level[login] = level
                    seconds = await cluster_seconds(client, login)
                    if seconds is not None:
                        snapshot.cluster[login] = seconds
                    succeeded += 1
                except FortyTwoAPIError:
                    return  # skip this student

        try:
            async with app_client(self._settings) as client:
                await asyncio.gather(*(one(client, login) for login in logins))
        except Exception:  # noqa: BLE001 - a background job must never crash the app
            logger.warning("Stats refresh failed", exc_info=True)
            return None

        if not succeeded:  # 42 is down
            logger.warning("Stats refresh got no data; keeping the old snapshot")
            return None
        return snapshot
