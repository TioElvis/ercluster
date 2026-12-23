"""Leaderboards ("Classifiche")."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class StatRow(BaseModel):
    login: str
    display_name: str | None = None
    avatar_url: str | None = None
    value: float  # a count, points, a level or seconds


class Standing(BaseModel):
    rank: int  # 1-based
    value: float


class StatsOut(BaseModel):
    # Live, from our database.
    followers: list[StatRow] = []
    daje: list[StatRow] = []
    posts: list[StatRow] = []
    comments: list[StatRow] = []
    # From 42, refreshed in the background.
    wallet: list[StatRow] = []
    cluster: list[StatRow] = []  # seconds logged in at the cluster
    level: list[StatRow] = []  # common core
    correction: list[StatRow] = []  # evaluation points
    # login -> ranking -> place, for every listed student and the caller.
    standings: dict[str, dict[str, Standing]] = {}
    ranked: dict[str, int] = {}  # ranking -> how many students are in it
    intra_ready: bool = False  # False until the first 42 snapshot is built
    intra_updated_at: datetime | None = None
