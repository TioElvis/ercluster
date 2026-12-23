"""A small in-process fixed-window rate limiter.

Enough for a single process; horizontal scaling needs a shared store.
"""

from __future__ import annotations

import time
from collections import defaultdict

from fastapi import Request, status
from fastapi.exceptions import HTTPException

from .config import get_settings


def client_ip(request: Request, hops: int | None = None) -> str:
    """The caller's address behind ``hops`` trusted reverse proxies.

    Each proxy appends what it saw to ``X-Forwarded-For``, so the client is the
    ``hops``-th entry from the END; anything further left is client-supplied.
    """
    if hops is None:
        hops = get_settings().trusted_proxy_hops
    forwarded = request.headers.get("x-forwarded-for")
    if hops > 0 and forwarded:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if len(parts) >= hops:
            return parts[-hops]
    return request.client.host if request.client else "unknown"


class FixedWindowRateLimiter:
    def __init__(self, *, max_requests: int, window_seconds: float) -> None:
        self._max = max_requests
        self._window = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._calls = 0

    def reset(self) -> None:
        self._hits.clear()

    def _sweep(self, window_start: float) -> None:
        """Forget idle keys so the table can't grow forever."""
        for key in [k for k, v in self._hits.items() if not v or v[-1] < window_start]:
            del self._hits[key]

    def check(self, request: Request) -> None:
        self.check_key(client_ip(request))

    def check_key(self, key: str) -> None:
        now = time.monotonic()
        window_start = now - self._window
        self._calls += 1
        if self._calls % 256 == 0:
            self._sweep(window_start)
        hits = [t for t in self._hits[key] if t >= window_start]
        if len(hits) >= self._max:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Aò, rallenta! Troppi tentativi, riprova tra un attimo.",
            )
        hits.append(now)
        self._hits[key] = hits


# Per IP.
auth_limiter = FixedWindowRateLimiter(max_requests=20, window_seconds=60.0)
# Per student.
upload_limiter = FixedWindowRateLimiter(max_requests=20, window_seconds=600.0)
post_limiter = FixedWindowRateLimiter(max_requests=10, window_seconds=600.0)
comment_limiter = FixedWindowRateLimiter(max_requests=20, window_seconds=60.0)
write_limiter = FixedWindowRateLimiter(max_requests=60, window_seconds=60.0)
search_limiter = FixedWindowRateLimiter(max_requests=60, window_seconds=60.0)
push_limiter = FixedWindowRateLimiter(max_requests=20, window_seconds=60.0)

ALL_LIMITERS = (
    auth_limiter,
    upload_limiter,
    post_limiter,
    comment_limiter,
    write_limiter,
    search_limiter,
    push_limiter,
)


def auth_rate_limiter(request: Request) -> None:
    """Dependency: throttle auth endpoints to 20 requests per minute and IP."""
    auth_limiter.check(request)
