"""Shared access to the 42 API (``42api`` package)."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone

from intra42 import AsyncClient

from ...core.config import Settings
from .parsing import parse_duration

API_ROOT = "https://api.intra.42.fr"
HTTP_TIMEOUT = 10.0

# api.intra.42.fr sits behind Cloudflare, which blocks the default httpx
# User-Agent from datacenter IPs. Only our own requests can send this one:
# ``42api`` 0.1.6 has no option for it (see MEMORY.md).
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)

# Logins are interpolated into URL paths: allow nothing else.
LOGIN_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")

# Cluster time is counted from before the Rome campus opened, i.e. from its first day.
CLUSTER_SINCE = date(2020, 1, 1)


def app_client(settings: Settings) -> AsyncClient:
    """A client authenticated as the application."""
    return AsyncClient(settings.forty_two_uid, settings.forty_two_secret)


async def cluster_seconds(client: AsyncClient, login: str) -> int | None:
    """Time logged in the cluster, or None if 42 sends something unexpected."""
    response = await client.request(
        "GET",
        f"/users/{login}/locations_stats",
        params={
            "begin_at": CLUSTER_SINCE.isoformat(),
            "end_at": datetime.now(timezone.utc).date().isoformat(),
        },
    )
    data = response.json()
    if not isinstance(data, dict):
        return None
    return sum(parse_duration(v) for v in data.values())
