"""Copy the data of the old 42-studenti database into the ercluster one.

    python scripts/import_old_data.py OLD_ENV_FILE NEW_ENV_FILE          # report only
    python scripts/import_old_data.py OLD_ENV_FILE NEW_ENV_FILE --apply  # copy

The two files are ``.env`` files: only ``DIRECT_URL`` (or ``DATABASE_URL``) is
read, and it is never printed. The old database is only read. ``--apply`` writes
in a single transaction and can be run again: rows already there are left as they
are (changes and deletions on the old side are not carried over).

Ids are kept, so ``/post/<id>`` links still work. A student who already logged in
on the new app is matched by login, and gets the old picture back if they have
none. Not copied: 42 tokens (encrypted with the old
key, renewed at login) and push subscriptions (bound to the old domain).
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select, text, update  # noqa: E402
from sqlalchemy.dialects.postgresql import insert  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine  # noqa: E402

from app.core.db_url import asyncpg_url_and_connect_args  # noqa: E402
from app.registry import Base  # noqa: E402

# Parents before children.
TABLES = (
    "users",
    "posts",
    "comments",
    "post_likes",
    "post_rsvps",
    "poll_options",
    "poll_votes",
    "follows",
    "event_interests",
    "notifications",
    "content_uploads",
)
USER_COLUMNS = ("user_id", "author_id", "follower_id", "followee_id", "recipient_id", "actor_id")
ENUM_COLUMNS = {
    "users": ("notify_posts",),
    "posts": ("category", "post_type", "poll_mode"),
    "notifications": ("type",),
}
SKIPPED_USER_COLUMNS = ("intra_access_token_enc", "intra_refresh_token_enc", "intra_token_expires_at")
BATCH = 500


def database_url(env_file: str) -> str:
    values = {}
    for line in Path(env_file).read_text().splitlines():
        key, separator, value = line.strip().partition("=")
        if separator and not key.startswith("#"):
            values[key.strip()] = value.strip().strip("\"'")
    url = values.get("DIRECT_URL") or values.get("DATABASE_URL")
    if not url:
        sys.exit(f"{env_file}: no DIRECT_URL or DATABASE_URL")
    return url


def identity(url: str) -> tuple:
    parts = urlsplit(asyncpg_url_and_connect_args(url)[0])
    return parts.username, parts.hostname, parts.path


def engine_for(url: str):
    safe, connect_args = asyncpg_url_and_connect_args(url)
    return create_async_engine(safe, connect_args=connect_args)


async def columns_by_table(conn: AsyncConnection) -> dict[str, set[str]]:
    rows = await conn.execute(
        text(
            "SELECT table_name, column_name FROM information_schema.columns "
            "WHERE table_schema = current_schema()"
        )
    )
    found: dict[str, set[str]] = {}
    for table, column in rows:
        found.setdefault(table, set()).add(column)
    return found


def convert(table: str, row: dict, columns: set[str], user_ids: dict) -> dict:
    new = {key: value for key, value in row.items() if key in columns}
    for column in USER_COLUMNS:
        if column in new:
            new[column] = user_ids.get(new[column], new[column])
    # The old app stored some enums by name (``STUDIO``), some by value.
    for column in ENUM_COLUMNS.get(table, ()):
        value = new[column].lower()
        new[column] = "poll" if value == "sondaggio" else value
    return new


async def copy(old: AsyncConnection, new: AsyncConnection, apply: bool) -> None:
    old_columns, new_columns = await columns_by_table(old), await columns_by_table(new)
    missing = [name for name in TABLES if name not in new_columns]
    if missing:
        sys.exit(f"The new database has no tables {missing}: run `alembic upgrade head` first.")
    if "id" in new_columns["post_likes"]:
        sys.exit("The 'new' database has the old schema: check the two addresses.")

    # Students already on the new app: same login, different id.
    users = Base.metadata.tables["users"]
    existing = dict((await new.execute(select(users.c.login, users.c.id))).all())
    old_users = [dict(r) for r in (await old.execute(text("SELECT * FROM users"))).mappings()]
    user_ids = {
        u["id"]: existing[u["login"]]
        for u in old_users
        if u["login"] in existing and existing[u["login"]] != u["id"]
    }

    print(f"{'table':18}{'old':>8}{'new now':>10}" + (f"{'added':>8}" if apply else ""))
    replies: list[tuple] = []
    for name in TABLES:
        table = Base.metadata.tables[name]
        before = await new.scalar(text(f'SELECT count(*) FROM "{name}"'))
        if name not in old_columns:
            print(f"{name:18}{'-':>8}{before:>10}")
            continue
        rows = [dict(r) for r in (await old.execute(text(f'SELECT * FROM "{name}"'))).mappings()]
        columns = set(table.columns.keys())
        if name == "users":
            columns -= set(SKIPPED_USER_COLUMNS)
            rows = [r for r in rows if r["login"] not in existing]
        converted = [convert(name, row, columns, user_ids) for row in rows]
        if name == "comments":
            # A reply may come before its parent: link them afterwards.
            replies = [(c["id"], c["parent_id"], c["updated_at"]) for c in converted if c["parent_id"]]
            for comment in converted:
                comment["parent_id"] = None
        total = len(old_users) if name == "users" else len(rows)
        line = f"{name:18}{total:>8}{before:>10}"
        if apply:
            for start in range(0, len(converted), BATCH):
                statement = insert(table).values(converted[start : start + BATCH])
                await new.execute(statement.on_conflict_do_nothing())
            after = await new.scalar(text(f'SELECT count(*) FROM "{name}"'))
            line += f"{after - before:>8}"
        print(line)

    if apply:
        # Students already on the new app keep their picture from before.
        for student in old_users:
            if student["login"] in existing and student["funny_avatar_url"]:
                await new.execute(
                    update(users)
                    .where(users.c.login == student["login"], users.c.funny_avatar_url.is_(None))
                    .values(funny_avatar_url=student["funny_avatar_url"])
                )
        comments = Base.metadata.tables["comments"]
        for comment_id, parent_id, updated_at in replies:
            await new.execute(
                update(comments)
                .where(comments.c.id == comment_id, comments.c.parent_id.is_(None))
                .values(parent_id=parent_id, updated_at=updated_at)
            )
    matched = len(existing.keys() & {u["login"] for u in old_users})
    print(f"Students already on the new app, matched by login: {matched}")


async def main(old_url: str, new_url: str, apply: bool) -> None:
    if identity(old_url) == identity(new_url):
        sys.exit("The two files point to the same database: nothing to do.")
    old_engine, new_engine = engine_for(old_url), engine_for(new_url)
    try:
        async with old_engine.connect() as old, new_engine.connect() as new:
            await old.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
            if not apply:
                await new.execute(text("SET TRANSACTION READ ONLY"))
            await copy(old, new, apply)
            if apply:
                await new.commit()
                print("Copied.")
            else:
                print("Report only: nothing was written. Add --apply to copy.")
    finally:
        await old_engine.dispose()
        await new_engine.dispose()


if __name__ == "__main__":
    arguments = [a for a in sys.argv[1:] if a != "--apply"]
    if len(arguments) != 2:
        sys.exit(__doc__)
    asyncio.run(
        main(database_url(arguments[0]), database_url(arguments[1]), "--apply" in sys.argv)
    )
