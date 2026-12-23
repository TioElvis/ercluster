"""Sections of the content and the paths allowed inside them."""

from __future__ import annotations

from ...core.errors import NotFoundError

SECTIONS = ("material", "archive")
KEEP = ".gitkeep"  # committed to create an empty folder
MAX_PATH = 512  # as stored with the uploader


def repo_path(section: str, rel: str = "") -> str:
    """Where ``rel`` of a section lives in the repository."""
    if section not in SECTIONS:
        raise NotFoundError("Sezione non valida.")
    return f"assets/{section}/{rel}"


def is_safe(rel: str) -> bool:
    """A relative path with no empty, dot or ``..`` segment and no backslash."""
    if not rel or len(rel) > MAX_PATH or rel != rel.strip() or "\\" in rel or "\x00" in rel:
        return False
    return all(part and not part.startswith(".") for part in rel.split("/"))
