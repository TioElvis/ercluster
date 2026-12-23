"""Substring search with user input."""

from __future__ import annotations

LIKE_ESCAPE = "\\"
MIN_QUERY = 2  # shorter queries don't filter


def like_pattern(q: str) -> str | None:
    """``%q%`` with the LIKE wildcards of ``q`` taken literally, or None if ``q``
    is too short to search."""
    q = q.strip()
    if len(q) < MIN_QUERY:
        return None
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
