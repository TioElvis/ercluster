"""Responses of the events routes."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    description: str | None
    location: str | None
    kind: str | None
    begin_at: datetime | None
    end_at: datetime | None
    max_people: int | None
    nbr_subscribers: int | None
    internal: bool
    interested: bool = False  # this student is signed up
    interest_count: int = 0


class Registrations(BaseModel):
    event_ids: list[int]  # events the student is signed up to


class InterestState(BaseModel):
    interested: bool
    interest_count: int


class EventAttendee(BaseModel):
    login: str
    display_name: str | None
    avatar_url: str | None = None  # the funny picture chosen here, never a 42 photo
