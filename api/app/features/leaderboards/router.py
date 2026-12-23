"""Leaderboards."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from ...core.deps import SessionDep, SettingsDep, per_app
from ...integrations.intra42.stats import IntraStats
from ..auth.deps import CurrentUser
from . import service
from .schemas import StatsOut

router = APIRouter(prefix="/students", tags=["leaderboards"])


@router.get("/stats", response_model=StatsOut)
async def stats(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    response: Response,
    intra: IntraStats = Depends(per_app(IntraStats)),
) -> StatsOut:
    # Short: the live rankings shouldn't be stale for long.
    response.headers["Cache-Control"] = "private, max-age=30"
    return await service.build(session, settings, intra, user.login)
