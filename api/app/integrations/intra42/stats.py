"""Background-refreshed snapshot for the leaderboards.

Wallet, level, evaluation points and cluster time exist only on 42 and cost two
calls per student, so they are not fetched per page view. Readers always get the
last good snapshot; a failed refresh keeps it.
"""

from __future__ import annotations

import asyncio
import logging
import time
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
        self._snapshot: StatsSnapshot | None = None
        self._fetched_at = 0.0
        self._task: asyncio.Task[None] | None = None

    def get(self, logins: list[str]) -> StatsSnapshot | None:
        """The current snapshot (None before the first build), starting a
        background refresh when it is missing or stale."""
        stale = (
            self._snapshot is None
            or time.monotonic() - self._fetched_at >= self._settings.stats_refresh_seconds
        )
        running = self._task is not None and not self._task.done()
        if stale and not running and logins:
            self._task = asyncio.create_task(self.refresh(list(logins)))
        return self._snapshot

    async def refresh(self, logins: list[str]) -> None:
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
            return

        if not succeeded:  # 42 is down: keep the previous snapshot
            logger.warning("Stats refresh got no data; keeping the old snapshot")
            return
        self._snapshot = snapshot
        self._fetched_at = time.monotonic()
