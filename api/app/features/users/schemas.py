"""User DTOs."""

from __future__ import annotations

import enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AvatarStyle(str, enum.Enum):
    """The look of a regenerated funny picture."""

    MALE = "male"
    FEMALE = "female"
    SURPRISE = "surprise"


class UserPublic(BaseModel):
    """A student as shown to other students."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    login: str
    display_name: str | None = None
    avatar_url: str | None = None
    campus: str | None = None


class UserMe(UserPublic):
    has_funny_avatar: bool = False


class AvatarRegenerate(BaseModel):
    """42 exposes no gender and we never guess it: the student picks."""

    style: AvatarStyle
