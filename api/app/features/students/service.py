"""Finding students."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from ...core.search import MIN_QUERY
from ...integrations.intra42.users import IntraUsers
from ..users import service as users
from .schemas import StudentPreviewItem

PREVIEW_LIMIT = 6


async def preview(
    session: AsyncSession, intra: IntraUsers, q: str, limit: int = PREVIEW_LIMIT
) -> list[StudentPreviewItem]:
    """A few suggestions while typing: students of the app first, then campus
    students who aren't on it yet."""
    q = q.strip()
    if len(q) < MIN_QUERY:
        return []
    items = [
        StudentPreviewItem(
            login=u.login, display_name=u.display_name, avatar_url=u.avatar_url, in_app=True
        )
        for u in await users.search(session, q, limit)
    ]
    if len(items) >= limit:
        return items
    seen = {item.login.lower() for item in items}
    for person in await intra.search_logins(q, limit):
        if len(items) < limit and person.login.lower() not in seen:
            seen.add(person.login.lower())
            items.append(
                StudentPreviewItem(
                    login=person.login, display_name=person.display_name, in_app=False
                )
            )
    return items
