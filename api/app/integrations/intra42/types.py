"""Plain data read from 42."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TokenBundle:
    access_token: str
    refresh_token: str | None
    expires_in: int


@dataclass(frozen=True)
class Me:
    """The logging-in student, from ``/v2/me``."""

    login: str
    display_name: str | None
    campus: str | None
    campus_ids: frozenset[int]


@dataclass(frozen=True)
class IntraEvent:
    id: int
    name: str | None
    description: str | None
    location: str | None
    kind: str | None
    begin_at: datetime | None
    end_at: datetime | None
    max_people: int | None
    nbr_subscribers: int | None
    internal: bool  # False for external / partner events


@dataclass(frozen=True)
class Person:
    """A login with its public name (attendee or search hit)."""

    login: str
    display_name: str | None


@dataclass(frozen=True)
class ProjectInfo:
    name: str
    status: str  # in_progress | waiting_for_correction | searching_a_group | finished | ...
    mark: int | None
    validated: bool | None


@dataclass(frozen=True)
class UserInfo:
    """A student's public 42 profile, read live."""

    login: str
    display_name: str | None
    campus: str | None  # primary campus name
    campus_ids: frozenset[int]
    level: float | None
    grade: str | None
    correction_point: int | None
    wallet: int | None
    location: str | None
    pool: str | None
    joined: datetime | None
    projects: tuple[ProjectInfo, ...] = ()
    achievements: tuple[str, ...] = ()
    cluster_seconds: int | None = None
    blackholed_at: datetime | None = None
    blackholed: bool = False
