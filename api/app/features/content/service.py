"""Writing the content: who may add, replace and delete what.

Materiale: anyone adds; only the uploader replaces or deletes. Archivio: the
special users only.
"""

from __future__ import annotations

import base64
import binascii

from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import Settings
from ...core.errors import ForbiddenError, NotFoundError
from ...integrations.github import write
from ...integrations.github.errors import GithubNotFound, GithubProtected
from ..users.models import User
from . import ownership, upload_guard
from .paths import KEEP, is_safe, repo_path
from .schemas import ContentList, ContributeIn, ContributeOut, DeleteIn, DeleteOut
from .store import ContentStore

_NOT_YOURS_FILE = (
    "'Sto file nun è tuo: solo chi l'ha caricato pò cambiallo. Usa n'artro nome."
)
_NOT_YOURS_DELETE = "Pòi elimina' solo quello che hai caricato te."


class UploadInvalid(Exception):
    def __init__(self, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status = status


async def with_permissions(
    session: AsyncSession, settings: Settings, user: User, listing: ContentList
) -> ContentList:
    """What this student may delete. A folder needs every file inside to be theirs."""
    if listing.section == "material":
        owned = await ownership.owned_paths(session, user.id, listing.section)
    elif settings.is_special_user(user.login):
        owned = None  # no restriction
    else:
        return listing
    files = [entry.path for entry in listing.entries]
    every = files + listing.hidden

    def deletable(folder: str) -> bool:
        inside = [path for path in every if path.startswith(f"{folder}/")]
        return bool(inside) and (owned is None or owned.issuperset(inside))

    return listing.model_copy(
        update={
            "deletable": [path for path in files if owned is None or path in owned],
            "deletable_folders": [f for f in listing.folders if deletable(f)],
        }
    )


def _require_writer(settings: Settings, user: User, section: str) -> None:
    if section == "archive" and not settings.is_special_user(user.login):
        raise ForbiddenError("Solo gli utenti speciali possono modificà l'archivio.")


def _checked_body(settings: Settings, data: ContributeIn, rel: str) -> str:
    """The upload as base64, after size and safety checks."""
    if not data.content:
        raise UploadInvalid("Contenuto mancante.")
    if data.encoding == "base64":
        try:
            raw = base64.b64decode(data.content, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise UploadInvalid("Contenuto base64 non valido.") from exc
    else:
        raw = data.content.encode("utf-8")
    if len(raw) > settings.max_upload_bytes:
        raise UploadInvalid(f"File troppo grande (max {settings.max_upload_mb} MiB).", 413)
    try:
        upload_guard.validate_upload(rel, raw)
    except upload_guard.UploadRejected as exc:
        raise UploadInvalid(exc.detail, exc.status) from exc
    return base64.b64encode(raw).decode("ascii")


def _author(user: User) -> write.Author:
    return write.Author(user.login, user.display_name)


async def contribute(
    session: AsyncSession,
    settings: Settings,
    store: ContentStore,
    user: User,
    data: ContributeIn,
) -> ContributeOut:
    _require_writer(settings, user, data.section)
    user_id = user.id
    rel = data.path
    if not is_safe(rel):
        raise UploadInvalid("Percorso non valido.")
    if data.create_folder:
        rel, content = f"{rel}/{KEEP}", ""
        if len(repo_path(data.section, rel)) > 512:
            raise UploadInvalid("Percorso troppo lungo.")
    else:
        content = _checked_body(settings, data, rel)

    mine = data.section != "material" or rel in await ownership.owned_paths(
        session, user_id, data.section
    )
    try:
        url, replaced = await write.put_file(
            settings,
            repo_path(data.section, rel),
            content,
            author=_author(user),
            message=(data.message or "").strip() or None,
            allow_overwrite=mine,
        )
    except GithubProtected as exc:
        raise ForbiddenError(_NOT_YOURS_FILE) from exc
    store.invalidate()
    if data.section == "material":
        await ownership.record(session, user_id, data.section, rel)
    return ContributeOut(url=url, action="updated" if replaced else "created")


async def delete(
    session: AsyncSession,
    settings: Settings,
    store: ContentStore,
    user: User,
    data: DeleteIn,
) -> DeleteOut:
    _require_writer(settings, user, data.section)
    if not is_safe(data.path):
        raise UploadInvalid("Percorso non valido.")
    owned = None  # no per-file restriction
    if data.section == "material":
        owned = await ownership.owned_paths(session, user.id, data.section)
        # A folder is checked file by file against the repository's tree.
        if not data.folder and data.path not in owned:
            raise ForbiddenError(_NOT_YOURS_DELETE)

    path = repo_path(data.section, data.path)
    message = (data.message or "").strip() or None
    try:
        if data.folder:
            url, gone = await write.delete_folder(
                settings,
                path,
                author=_author(user),
                message=message,
                allowed=None if owned is None else {repo_path(data.section, p) for p in owned},
            )
        else:
            url = await write.delete_file(
                settings, path, author=_author(user), message=message
            )
            gone = [path]
    except GithubProtected as exc:
        raise ForbiddenError(_NOT_YOURS_DELETE) from exc
    except GithubNotFound as exc:
        raise NotFoundError("Nun esiste.") from exc
    store.invalidate()
    if data.section == "material":
        prefix = repo_path(data.section)
        await ownership.forget(session, data.section, [p.removeprefix(prefix) for p in gone])
    return DeleteOut(url=url)
