"""Reading the content, live from GitHub and cached in memory only.

The server never writes the repository's content to disk.
"""

from __future__ import annotations

import asyncio
import time
from collections import OrderedDict

from ...core.config import Settings
from ...core.errors import ContentUnavailableError, NotFoundError
from ...integrations.github import read
from ...integrations.github.errors import GithubError, GithubNotFound
from .paths import is_safe, repo_path
from .schemas import ContentEntry, ContentFile, ContentList

_TEXT_EXT = {".md", ".markdown", ".txt", ".csv", ".json", ".yml", ".yaml", ".log"}
_IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
_MIME = {
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".txt": "text/plain",
    ".log": "text/plain",
    ".csv": "text/csv",
    ".json": "application/json",
    ".yml": "text/yaml",
    ".yaml": "text/yaml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".pdf": "application/pdf",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".zip": "application/zip",
}

_MAX_TEXT_BYTES = 512 * 1024
_MAX_FILE_BYTES = 25 * 1024 * 1024  # never below the upload limit
_CACHE_BYTES = 32 * 1024 * 1024
_CACHE_ITEM_BYTES = 5 * 1024 * 1024


def _suffix(name: str) -> str:
    return f".{name.rsplit('.', 1)[-1].lower()}" if "." in name else ""


def mime_of(name: str) -> str:
    return _MIME.get(_suffix(name), "application/octet-stream")


def _kind_of(name: str) -> str:
    suffix = _suffix(name)
    if suffix in _TEXT_EXT:
        return "text"
    if suffix in _IMAGE_EXT:
        return "image"
    return "pdf" if suffix == ".pdf" else "other"


def _listing(section: str, blobs: list[read.Blob]) -> ContentList:
    prefix = repo_path(section)
    entries: list[ContentEntry] = []
    folders: set[str] = set()
    hidden: list[str] = []
    for blob in blobs:
        if not blob.path.startswith(prefix):
            continue
        rel = blob.path.removeprefix(prefix)
        *parents, name = rel.split("/")
        if any(part.startswith(".") for part in parents):
            hidden.append(rel)
            continue
        # Every ancestor is a folder, even if it only holds a .gitkeep.
        folders.update("/".join(parents[:i]) for i in range(1, len(parents) + 1))
        if name.startswith("."):
            hidden.append(rel)
            continue
        entries.append(
            ContentEntry(
                path=rel,
                name=name,
                folder="/".join(parents),
                size=blob.size,
                kind=_kind_of(name),
                mime=mime_of(name),
            )
        )
    entries.sort(key=lambda entry: entry.path)
    return ContentList(
        section=section, entries=entries, folders=sorted(folders), hidden=hidden
    )


class ContentStore:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._tree: tuple[float, list[read.Blob]] | None = None
        self._lock = asyncio.Lock()
        self._files: OrderedDict[str, tuple[float, bytes]] = OrderedDict()

    def _fresh(self, fetched_at: float) -> bool:
        return time.monotonic() - fetched_at < self._settings.github_cache_ttl

    async def listing(self, section: str) -> ContentList:
        repo_path(section)  # unknown sections never reach GitHub
        async with self._lock:
            if self._tree is None or not self._fresh(self._tree[0]):
                try:
                    blobs = await read.list_blobs(self._settings)
                except GithubError as exc:
                    raise ContentUnavailableError("GitHub non raggiungibile.") from exc
                self._tree = (time.monotonic(), blobs)
            return _listing(section, self._tree[1])

    async def file(self, section: str, rel: str, max_bytes: int | None = None) -> bytes:
        if not is_safe(rel):
            raise NotFoundError("File non trovato.")
        path = repo_path(section, rel)
        if max_bytes is None:
            max_bytes = max(_MAX_FILE_BYTES, self._settings.max_upload_bytes)
        hit = self._files.get(path)
        if hit and self._fresh(hit[0]):
            self._files.move_to_end(path)
            if len(hit[1]) > max_bytes:
                raise NotFoundError("File troppo grande.")
            return hit[1]
        try:
            data = await read.read_file(self._settings, path, max_bytes)
        except GithubNotFound as exc:
            raise NotFoundError("File non trovato.") from exc
        except GithubError as exc:
            raise ContentUnavailableError("GitHub non raggiungibile.") from exc
        self._remember(path, data)
        return data

    async def text(self, section: str, rel: str) -> ContentFile:
        name = rel.rsplit("/", 1)[-1]
        if _suffix(name) not in _TEXT_EXT:
            raise NotFoundError("Questo file non si può mostrare come testo.")
        data = await self.file(section, rel, _MAX_TEXT_BYTES)
        return ContentFile(path=rel, name=name, content=data.decode("utf-8", errors="replace"))

    def _remember(self, path: str, data: bytes) -> None:
        if len(data) > _CACHE_ITEM_BYTES:
            return
        self._files[path] = (time.monotonic(), data)
        self._files.move_to_end(path)
        while sum(len(item[1]) for item in self._files.values()) > _CACHE_BYTES:
            self._files.popitem(last=False)

    def invalidate(self) -> None:
        """After a commit, so that the change shows at once."""
        self._tree = None
        self._files.clear()
