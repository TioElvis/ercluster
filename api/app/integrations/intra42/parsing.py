"""Pure functions that read 42 payloads."""

from __future__ import annotations

import re
from datetime import datetime, timezone

from .types import ProjectInfo

_DURATION = re.compile(r"^(\d+):(\d{1,2}):(\d{1,2})(?:\.\d+)?$")

_COMMON_CORE_CURSUS_ID = 21
_COMMON_CORE_SLUG = "42cursus"

# An event is external when 42 says so (``kind``) or its location is a real
# off-campus address; a location that names the campus keeps it internal.
_EXTERNAL_KINDS = {"extern", "partnership"}
_CAMPUS_LOC_HINTS = ("42", "cluster", "campus")
_EXTERNAL_LOC_HINTS = ("via ", "viale", "piazza", "largo ", "corso ", "strada ", "(rm)", "(roma)")


def parse_duration(value: object) -> int:
    """``"03:25:41.123456"`` to seconds. Anything malformed counts as 0."""
    if not isinstance(value, str):
        return 0
    match = _DURATION.match(value.strip())
    if not match:
        return 0
    hours, minutes, seconds = (int(x) for x in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def event_is_internal(kind: str | None, location: str | None) -> bool:
    if (kind or "").lower() in _EXTERNAL_KINDS:
        return False
    place = (location or "").lower()
    if place and not any(h in place for h in _CAMPUS_LOC_HINTS):
        if any(h in place for h in _EXTERNAL_LOC_HINTS):
            return False
    return True


def parse_campus(data: dict) -> tuple[str | None, frozenset[int]]:
    """Primary campus name and every campus id of a user payload."""
    campuses = [c for c in data.get("campus") or [] if isinstance(c, dict)]
    memberships = [m for m in data.get("campus_users") or [] if isinstance(m, dict)]
    ids = {c["id"] for c in campuses if isinstance(c.get("id"), int)}
    ids |= {m["campus_id"] for m in memberships if isinstance(m.get("campus_id"), int)}
    primary = next((m.get("campus_id") for m in memberships if m.get("is_primary")), None)
    name = None
    if primary is not None:
        name = next((c.get("name") for c in campuses if c.get("id") == primary), None)
    if name is None and campuses:
        name = campuses[0].get("name")
    return name, frozenset(ids)


def main_cursus(data: dict) -> dict | None:
    """The **common-core** cursus_user, never the Piscine or another cursus."""
    for entry in data.get("cursus_users") or []:
        if not isinstance(entry, dict):
            continue
        cursus = entry.get("cursus")
        slug = cursus.get("slug") if isinstance(cursus, dict) else None
        if entry.get("cursus_id") == _COMMON_CORE_CURSUS_ID or slug == _COMMON_CORE_SLUG:
            return entry
    return None


def parse_cursus(data: dict) -> tuple[float | None, str | None]:
    """(level, grade) of the common core."""
    entry = main_cursus(data)
    if entry is None:
        return None, None
    raw = entry.get("level")
    level = round(float(raw), 2) if isinstance(raw, (int, float)) else None
    grade = entry.get("grade") if isinstance(entry.get("grade"), str) else None
    return level, grade


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def parse_blackhole(data: dict) -> tuple[datetime | None, bool]:
    """(black-hole date, fell into it). Fallen means the common core already
    ended and the grade is not "Member"."""
    entry = main_cursus(data)
    if entry is None:
        return None, False
    ended = _parse_datetime(entry.get("end_at"))
    graduated = (entry.get("grade") or "").lower() == "member"
    fell = ended is not None and ended <= datetime.now(timezone.utc) and not graduated
    return _parse_datetime(entry.get("blackholed_at")), fell


def parse_projects(data: dict) -> tuple[ProjectInfo, ...]:
    """Common-core projects: ongoing first, then finished (newest first), then the rest."""
    core = main_cursus(data)
    if core is None:
        return ()
    cursus = core.get("cursus")
    core_id = (
        core.get("cursus_id")
        or (cursus.get("id") if isinstance(cursus, dict) else None)
        or _COMMON_CORE_CURSUS_ID
    )
    items = [
        p
        for p in data.get("projects_users") or []
        if isinstance(p, dict) and core_id in (p.get("cursus_ids") or [])
    ]
    ongoing = {"in_progress", "waiting_for_correction", "searching_a_group"}
    current = [p for p in items if p.get("status") in ongoing]
    finished = sorted(
        (p for p in items if p.get("status") == "finished"),
        key=lambda p: p.get("marked_at") or "",
        reverse=True,
    )
    other = [p for p in items if p.get("status") not in ongoing | {"finished"}]

    result: list[ProjectInfo] = []
    for item in current + finished + other:
        project = item.get("project")
        name = (project.get("name") or project.get("slug")) if isinstance(project, dict) else None
        if not name:
            continue
        mark = item.get("final_mark")
        validated = item.get("validated?")
        result.append(
            ProjectInfo(
                name=str(name),
                status=str(item.get("status") or ""),
                mark=int(mark) if isinstance(mark, (int, float)) else None,
                validated=validated if isinstance(validated, bool) else None,
            )
        )
    return tuple(result)


def parse_achievements(data: dict, limit: int = 24) -> tuple[str, ...]:
    """Distinct achievement names."""
    names = (a.get("name") for a in data.get("achievements") or [] if isinstance(a, dict))
    return tuple(dict.fromkeys(n for n in names if isinstance(n, str)))[:limit]
