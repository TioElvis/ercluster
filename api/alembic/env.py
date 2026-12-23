"""Alembic environment: async engine on DIRECT_URL (a direct connection, which
migrations need behind a transaction pooler)."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.db_url import asyncpg_url_and_connect_args
from app.registry import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

url, connect_args = asyncpg_url_and_connect_args(get_settings().direct_url)


def _run(**options) -> None:
    context.configure(target_metadata=Base.metadata, compare_type=True, **options)
    with context.begin_transaction():
        context.run_migrations()


async def _run_online() -> None:
    engine = create_async_engine(url, poolclass=NullPool, connect_args=connect_args)
    async with engine.connect() as connection:
        await connection.run_sync(lambda sync: _run(connection=sync))
    await engine.dispose()


if context.is_offline_mode():
    _run(url=url, literal_binds=True, dialect_opts={"paramstyle": "named"})
else:
    asyncio.run(_run_online())
