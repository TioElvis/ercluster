---
name: alembic-migration
description: Use when changing SQLAlchemy models or the database schema in api/.
---

# Alembic migration

1. Change the model in `app/features/<name>/models.py`.
2. `alembic revision --autogenerate -m "short description"`
3. Review by hand: autogenerate misses custom indexes, server defaults and
   renames (shown as drop plus add).
4. Write a real `downgrade()`. Keep revision ids within 32 characters.
5. `alembic upgrade head && alembic downgrade -1 && alembic upgrade head` on a
   local or throwaway database, never on production.
6. `pytest` (tests use SQLite built from the models).
