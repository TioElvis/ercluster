"""The student directory and search suggestions."""

from __future__ import annotations

from pydantic import BaseModel

from ..users.schemas import UserPublic


class StudentPage(BaseModel):
    items: list[UserPublic]
    total: int
    page: int  # 1-based, clamped to the last page
    pages: int  # at least 1


class StudentPreviewItem(BaseModel):
    """A suggestion: a student of the app, or someone only on the Intra."""

    login: str
    display_name: str | None = None
    avatar_url: str | None = None
    in_app: bool
