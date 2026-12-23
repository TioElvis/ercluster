"""Make a Postgres URL safe for asyncpg (Supabase pooler included)."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_SCHEMES = ("postgresql+asyncpg", "postgresql+psycopg", "postgresql", "postgres")

# Query params of libpq/Prisma-style URLs that asyncpg's connect() rejects.
_DROP_PARAMS = {"channel_binding", "connect_timeout", "options", "target_session_attrs"}


def _coerce_driver(url: str) -> str:
    for scheme in _SCHEMES:
        if url.startswith(scheme + "://"):
            return "postgresql+asyncpg" + url[len(scheme) :]
    return url


def asyncpg_url_and_connect_args(raw: str) -> tuple[str, dict[str, Any]]:
    """Return an asyncpg-safe URL plus its connect args.

    SQLite URLs are left untouched. ``sslmode`` becomes asyncpg's ``ssl`` and,
    behind a transaction pooler (port 6543, ``pooler`` host or
    ``pgbouncer=true``), prepared-statement caching is disabled.
    """
    if not raw or raw.startswith("sqlite"):
        return raw, {}

    parts = urlsplit(_coerce_driver(raw))
    connect_args: dict[str, Any] = {}
    pooled = parts.port == 6543 or "pooler" in (parts.hostname or "")
    kept: list[tuple[str, str]] = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        lowered = key.lower()
        if lowered == "pgbouncer":
            pooled = pooled or value.lower() == "true"
        elif lowered == "sslmode":
            if value.lower() not in {"disable", "allow"}:
                connect_args["ssl"] = True
        elif lowered not in _DROP_PARAMS:
            kept.append((key, value))

    if pooled:
        connect_args["statement_cache_size"] = 0

    clean = (parts.scheme, parts.netloc, parts.path, urlencode(kept), parts.fragment)
    return urlunsplit(clean), connect_args
