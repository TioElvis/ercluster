"""Profiles: identity and figures live from 42, activity from our database.

Only students of the campus are shown, and nothing read from 42 is stored.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import Settings
from ...core.errors import NotFoundError
from ...integrations.intra42.errors import IntraUserNotFound
from ...integrations.intra42.users import IntraUsers
from ..follows import service as follows
from ..posts import activity
from ..users import service as users
from ..users.models import User
from .schemas import ActivityStats, Intra42Info, ProfileOut

_NOT_FOUND = "Studente non trovato"


async def get_profile(
    session: AsyncSession,
    settings: Settings,
    intra: IntraUsers,
    viewer: User,
    login: str,
) -> ProfileOut:
    try:
        info = await intra.profile(login)
    except IntraUserNotFound as exc:
        raise NotFoundError(_NOT_FOUND) from exc
    # Another campus looks exactly like a login that doesn't exist.
    if settings.forty_two_campus_id not in info.campus_ids:
        raise NotFoundError(_NOT_FOUND)

    profile = ProfileOut(
        login=info.login,
        display_name=info.display_name,
        avatar_url=None,  # never the 42 photo
        campus=info.campus,
        is_me=info.login == viewer.login,
        activity=ActivityStats(),
        intra=Intra42Info.model_validate(info),
    )
    local = await users.get_by_login(session, info.login)
    if local is not None:
        profile.avatar_url = local.funny_avatar_url
        profile.activity = ActivityStats.model_validate(
            await activity.of_student(session, local.id)
        )
        profile.followers, profile.following, profile.is_following = await follows.relation(
            session, local.id, viewer.id
        )
        profile.followable = not profile.is_me
    return profile
