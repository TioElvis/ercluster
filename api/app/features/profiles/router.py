"""Your own profile and other students' profiles."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response

from ...core.deps import SessionDep, SettingsDep, per_app
from ...integrations.intra42.errors import IntraUnavailableError
from ...integrations.intra42.users import IntraUsers
from ..auth.deps import CurrentUser
from . import service
from .schemas import ProfileOut

router = APIRouter(prefix="/profile", tags=["profile"])

Intra = Annotated[IntraUsers, Depends(per_app(IntraUsers))]


async def _profile(session, settings, intra, viewer, login, response) -> ProfileOut:
    try:
        profile = await service.get_profile(session, settings, intra, viewer, login)
    except IntraUnavailableError as exc:
        raise HTTPException(
            503, "Profilo 42 non disponibile proprio mo'. Riprova tra poco."
        ) from exc
    # Your own page must show a new picture straight away.
    response.headers["Cache-Control"] = (
        "private, no-store"
        if profile.is_me
        else f"private, max-age={settings.http_cache_seconds}"
    )
    return profile


@router.get("", response_model=ProfileOut)
async def my_profile(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    intra: Intra,
    response: Response,
) -> ProfileOut:
    return await _profile(session, settings, intra, user, user.login, response)


@router.get("/{login}", response_model=ProfileOut)
async def student_profile(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    intra: Intra,
    response: Response,
    login: str = Path(min_length=1, max_length=64),
) -> ProfileOut:
    return await _profile(session, settings, intra, user, login, response)
