"""A student's profile."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ActivityStats(BaseModel):
    """What the student has done in this app."""

    model_config = ConfigDict(from_attributes=True)

    posts: int = 0
    comments: int = 0
    daje_received: int = 0
    rsvps: int = 0


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    status: str
    mark: int | None = None
    validated: bool | None = None


class Intra42Info(BaseModel):
    """Public figures read live from 42."""

    model_config = ConfigDict(from_attributes=True)

    level: float | None = None
    grade: str | None = None
    correction_point: int | None = None
    wallet: int | None = None
    location: str | None = None  # cluster seat, if logged in
    pool: str | None = None
    joined: datetime | None = None
    projects: list[ProjectOut] = []
    achievements: list[str] = []
    cluster_seconds: int | None = None
    blackholed_at: datetime | None = None
    blackholed: bool = False


class ProfileOut(BaseModel):
    login: str
    display_name: str | None
    avatar_url: str | None
    campus: str | None
    is_me: bool
    activity: ActivityStats
    intra: Intra42Info
    followers: int = 0
    following: int = 0
    is_following: bool = False  # does the viewer follow this student?
    followable: bool = False  # has an account here and isn't the viewer
