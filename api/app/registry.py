"""Importing this module registers every table on ``Base.metadata``."""

from __future__ import annotations

from .core.models import Base
from .features.content.models import ContentUpload
from .features.events.models import EventInterest
from .features.follows.models import Follow
from .features.leaderboards.models import StatsCache
from .features.notifications.models import Notification, PushSubscription
from .features.posts.models import (
    Comment,
    PollOption,
    PollVote,
    Post,
    PostLike,
    PostRSVP,
)
from .features.users.models import User

__all__ = [
    "Base",
    "Comment",
    "ContentUpload",
    "EventInterest",
    "Follow",
    "Notification",
    "PollOption",
    "PollVote",
    "Post",
    "PostLike",
    "PostRSVP",
    "PushSubscription",
    "StatsCache",
    "User",
]
