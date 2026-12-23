---
name: api-feature
description: Use when adding, porting or changing backend code in api/ (FastAPI routes, services, models, schemas, tests).
---

# Backend feature

Code lives in `api/app/features/<name>/`: `router.py` (HTTP), `service.py`
(rules and ownership), `models.py` (SQLAlchemy), `schemas.py` (Pydantic 2).

1. Model; import it where Alembic collects models.
2. Schemas with bounded inputs. Never return ORM objects or secrets.
3. Service: async, takes a session and the acting user, raises domain errors
   from `core/errors.py`. No FastAPI imports.
4. Router: register it in `app/main.py`; rate-limit writes and expensive reads.
5. Tests in `api/tests/<name>/`: happy path, 401, another user's resource, 422.

Ownership checks belong in the service. Settings only through `core/config.py`.

Verify: `cd api && source .venv/bin/activate && pytest`
