"""Shared FastAPI dependencies."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, TypeVar

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from .config import Settings, get_settings
from .database import get_session

SettingsDep = Annotated[Settings, Depends(get_settings)]
SessionDep = Annotated[AsyncSession, Depends(get_session)]

T = TypeVar("T")


def per_app(factory: Callable[[Settings], T]) -> Callable[..., T]:
    """Dependency for an object built once per application, so that every request
    shares its cache."""
    name = f"shared_{factory.__module__}_{factory.__qualname__}".replace(".", "_")

    def dependency(request: Request, settings: SettingsDep) -> T:
        state = request.app.state
        if not hasattr(state, name):
            setattr(state, name, factory(settings))
        return getattr(state, name)

    return dependency
