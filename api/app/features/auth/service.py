"""Login and logout rules."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import Settings
from ...core.errors import ForbiddenError
from ...core.security import TokenError, create_access_token, decode_claims
from ...integrations.intra42 import oauth
from ..users import service as users


async def login(session: AsyncSession, settings: Settings, code: str) -> str:
    """Finish the OAuth flow and return our session token.

    Only students of the configured campus get in: if ``/me`` can't confirm it,
    the login is refused. Raises :class:`ForbiddenError` then, or
    :class:`IntraAuthRequired` if 42 refuses the exchange.
    """
    bundle = await oauth.exchange_code(settings, code)
    me = await oauth.fetch_me(bundle.access_token)
    if settings.forty_two_campus_id not in me.campus_ids:
        raise ForbiddenError(f"{me.login} is not on campus {settings.forty_two_campus_id}")
    user = await users.upsert_from_intra(session, me)
    users.store_tokens(user, bundle)
    await session.commit()
    return create_access_token(
        settings, user_id=user.id, login=user.login, token_version=user.token_version
    )


async def revoke(session: AsyncSession, settings: Settings, token: str) -> None:
    """Invalidate the session server-side, so a copied cookie dies too."""
    try:
        user_id, version = decode_claims(settings, token)
    except TokenError:
        return
    user = await users.get_by_id(session, user_id)
    if user is not None and user.token_version == version:
        user.token_version += 1
        await session.commit()
