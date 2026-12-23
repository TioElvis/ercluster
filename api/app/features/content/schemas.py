"""Materiale and Archivio."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Section = Literal["material", "archive"]


class ContentEntry(BaseModel):
    path: str  # relative to the section, e.g. "exam02/help.md"
    name: str
    folder: str  # "" at the root of the section
    size: int
    kind: Literal["text", "image", "pdf", "other"]  # how the UI should show it
    mime: str


class ContentList(BaseModel):
    section: Section
    entries: list[ContentEntry]
    folders: list[str] = []  # every folder, empty ones too, sorted
    # What the current student may delete (a deletable file may also be replaced).
    deletable: list[str] = []
    deletable_folders: list[str] = []
    # Files that aren't listed (.gitkeep, dotfiles) but go away with their folder.
    hidden: list[str] = Field(default_factory=list, exclude=True)


class ContentFile(BaseModel):
    path: str
    name: str
    content: str


class ContentStatus(BaseModel):
    can_archive: bool  # special user: may write to the archive
    max_upload_mb: int


class ContributeIn(BaseModel):
    section: Section
    # With ``create_folder`` this is the folder to create and ``content`` is ignored.
    path: str = Field(min_length=1, max_length=512)
    content: str = ""  # size checked against MAX_UPLOAD_MB
    encoding: Literal["utf-8", "base64"] = "utf-8"
    message: str | None = Field(default=None, max_length=200)
    create_folder: bool = False


class ContributeOut(BaseModel):
    url: str
    action: Literal["created", "updated"]


class DeleteIn(BaseModel):
    section: Section
    path: str = Field(min_length=1, max_length=512)
    folder: bool = False  # delete the whole folder in one commit
    message: str | None = Field(default=None, max_length=200)


class DeleteOut(BaseModel):
    url: str
    action: Literal["deleted"] = "deleted"
