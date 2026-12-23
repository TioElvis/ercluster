"""Constraints, cascades and agreement between models and migration."""

from __future__ import annotations

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from alembic.operations import Operations
from sqlalchemy import create_engine, func, insert, inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.core.database import get_sessionmaker
from app.registry import (
    Base,
    Comment,
    Follow,
    Notification,
    Post,
    PostLike,
    User,
)


async def _alice_with_post():
    async with get_sessionmaker()() as session:
        alice = User(login="alice")
        session.add(alice)
        await session.flush()
        post = Post(author_id=alice.id, content="ciao", category="studio")
        session.add(post)
        await session.commit()
        return alice.id, post.id


async def _rejected(row) -> None:
    async with get_sessionmaker()() as session:
        session.add(row)
        with pytest.raises(IntegrityError):
            await session.commit()


async def test_values_are_stored_and_server_defaults_readable(engine):
    alice_id, _ = await _alice_with_post()
    async with get_sessionmaker()() as session:
        # A row written without the ORM gets database defaults the ORM can read.
        await session.execute(
            text("INSERT INTO posts (id, author_id, content, category) VALUES (:i, :a, 'x', 'studio')"),
            {"i": "0" * 32, "a": alice_id.hex},
        )
        types = (await session.execute(select(Post.post_type))).scalars().all()
        assert [t.value for t in types] == ["post", "post"]


async def test_database_rejects_invalid_rows(engine):
    alice_id, post_id = await _alice_with_post()
    await _rejected(Follow(follower_id=alice_id, followee_id=alice_id))
    await _rejected(Post(author_id=alice_id, content="x", category="studio", max_participants=0))
    async with get_sessionmaker()() as session:
        await session.execute(insert(PostLike).values(user_id=alice_id, post_id=post_id))
        with pytest.raises(IntegrityError):
            await session.execute(insert(PostLike).values(user_id=alice_id, post_id=post_id))
    async with get_sessionmaker()() as session:
        with pytest.raises(IntegrityError):
            await session.execute(text("UPDATE posts SET category = 'nope'"))


async def test_deleting_a_user_removes_everything_of_theirs(engine):
    alice_id, post_id = await _alice_with_post()
    async with get_sessionmaker()() as session:
        session.add(Comment(post_id=post_id, author_id=alice_id, content="c"))
        session.add(PostLike(user_id=alice_id, post_id=post_id))
        session.add(Notification(recipient_id=alice_id, actor_id=alice_id, type="post"))
        await session.commit()
        await session.execute(text("DELETE FROM users"))
        for model in (Post, Comment, PostLike, Notification):
            assert await session.scalar(select(func.count()).select_from(model)) == 0


def test_migration_matches_the_models():
    script = ScriptDirectory.from_config(Config("alembic.ini"))
    revisions = list(script.walk_revisions())[::-1]  # oldest first
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        context = MigrationContext.configure(connection)
        with Operations.context(context):
            for revision in revisions:
                revision.module.upgrade()
            assert compare_metadata(context, Base.metadata) == []
            for revision in reversed(revisions):
                revision.module.downgrade()
        assert inspect(connection).get_table_names() == []
