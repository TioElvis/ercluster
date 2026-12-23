"""Public student data: login suggestions and live profiles."""

from __future__ import annotations

import asyncio
import time

from intra42 import AsyncClient
from intra42.exceptions import FortyTwoAPIError, NotFoundError

from ...core.config import Settings
from .client import LOGIN_RE, app_client, cluster_seconds
from .errors import IntraUnavailableError, IntraUserNotFound
from .parsing import (
    parse_achievements,
    parse_blackhole,
    parse_campus,
    parse_cursus,
    parse_projects,
)
from .types import Person, UserInfo

_PROFILE_CACHE_MAX = 512
_SEARCH_CACHE_MAX = 256
_SEARCH_CACHE_TTL = 60.0


def _pool_label(user: object) -> str | None:
    month = getattr(user, "pool_month", None)
    year = getattr(user, "pool_year", None)
    return f"{str(month).capitalize()} {year}" if month and year else None


class IntraUsers:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._profiles: dict[str, tuple[float, UserInfo]] = {}
        self._profile_lock = asyncio.Lock()
        self._searches: dict[str, tuple[float, list[Person]]] = {}

    async def search_logins(self, prefix: str, limit: int = 6) -> list[Person]:
        """Campus logins starting with ``prefix``. Best effort: it feeds an
        optional preview, so failures give ``[]``."""
        prefix = prefix.strip().lower()
        if len(prefix) < 2 or not LOGIN_RE.fullmatch(prefix):
            return []
        now = time.monotonic()
        hit = self._searches.get(prefix)
        if hit and now - hit[0] < _SEARCH_CACHE_TTL:
            return hit[1][:limit]
        params = {
            # 42 ranges compare strings; a run of "z" works as the upper bound.
            # /campus/{id}/users would ignore the range.
            "range[login]": f"{prefix},{prefix}{'z' * 12}",
            "filter[primary_campus_id]": str(self._settings.forty_two_campus_id),
            "sort": "login",
            "page[size]": str(max(limit, 1)),
        }
        try:
            async with app_client(self._settings) as client:
                rows = (await client.request("GET", "/users", params=params)).json()
        except FortyTwoAPIError:
            return []
        people = [
            Person(u["login"], u.get("displayname") or u.get("usual_full_name"))
            for u in (rows if isinstance(rows, list) else [])
            if isinstance(u, dict) and isinstance(u.get("login"), str) and u["login"]
        ]
        if len(self._searches) >= _SEARCH_CACHE_MAX and prefix not in self._searches:
            self._searches.pop(next(iter(self._searches)))
        self._searches[prefix] = (now, people)
        return people[:limit]

    def _cached(self, login: str) -> UserInfo | None:
        hit = self._profiles.get(login)
        if hit and time.monotonic() - hit[0] < self._settings.events_cache_ttl:
            return hit[1]
        return None

    async def profile(self, login: str) -> UserInfo:
        """A live profile, cached per login.

        Raises :class:`IntraUserNotFound` or :class:`IntraUnavailableError`.
        """
        login = login.strip().lower()
        if not LOGIN_RE.fullmatch(login):
            raise IntraUserNotFound(login)
        if info := self._cached(login):
            return info
        async with self._profile_lock:
            if info := self._cached(login):
                return info
            info = await self._fetch_profile(login)
            if len(self._profiles) >= _PROFILE_CACHE_MAX and login not in self._profiles:
                self._profiles.pop(min(self._profiles, key=lambda k: self._profiles[k][0]))
            self._profiles[login] = (time.monotonic(), info)
            return info

    async def _fetch_profile(self, login: str) -> UserInfo:
        try:
            async with app_client(self._settings) as client:
                user = await client.users.get(login)
                seconds = await self._optional_cluster_seconds(client, login)
        except NotFoundError as exc:
            raise IntraUserNotFound(login) from exc
        except FortyTwoAPIError as exc:
            raise IntraUnavailableError("Couldn't fetch the profile from 42") from exc
        data = user.model_extra or {}
        campus, campus_ids = parse_campus(data)
        level, grade = parse_cursus(data)
        blackholed_at, blackholed = parse_blackhole(data)
        return UserInfo(
            login=user.login or login,
            display_name=user.displayname or getattr(user, "usual_full_name", None),
            campus=campus,
            campus_ids=campus_ids,
            level=level,
            grade=grade,
            correction_point=_int_or_none(user.correction_point),
            wallet=_int_or_none(user.wallet),
            location=user.location,
            pool=_pool_label(user),
            joined=getattr(user, "created_at", None),
            projects=parse_projects(data),
            achievements=parse_achievements(data),
            cluster_seconds=seconds,
            blackholed_at=blackholed_at,
            blackholed=blackholed,
        )

    async def _optional_cluster_seconds(self, client: AsyncClient, login: str) -> int | None:
        try:
            return await cluster_seconds(client, login)
        except FortyTwoAPIError:
            return None  # the rest of the profile still loads


def _int_or_none(value: object) -> int | None:
    return None if value is None else int(value)  # type: ignore[call-overload]
