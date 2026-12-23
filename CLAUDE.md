# ercluster: project rules

Web app of a student community in Rome (42 Roma campus). Monorepo: FastAPI
backend (`api/`), Next.js frontend (`web/`), design references (`assets/`).

It is a reorganized rewrite of `~/Projects/42-studenti`, which is read-only
reference material. The port is in progress: parts of the layout do not exist yet.

The app presents itself as a community from Rome ("Siamo una community di Roma").

## Language
- English: code, identifiers, comments, docs.
- Italian stays in page routes (`/eventi`, `/studenti`, `/classifiche`,
  `/materiale`, `/archivio`, `/impostazioni`, `/notifiche`) and in post
  category values (`studio`, `cerco_team`, `evento_casuale`, `mercatino`,
  `off_topic`).
- UI strings: Italian (romanesco) and English.

## Layout
```
api/app/core/           config, database, security, errors, middleware, deps
api/app/integrations/   intra42/, github/
api/app/features/<name>/  router.py, service.py, models.py, schemas.py
web/src/app/            routes only
web/src/features/<name>/  components/, api.ts, types.ts
web/src/shared/         ui/, layout/, lib/, providers/
web/src/i18n/           it/, en/ (one file per feature)
web/src/styles/         globals.css, themes/
```

## Rules
- No `42` in URL paths: login is `/auth/login`, the OAuth callback is
  `/auth/callback`.
- Features depend on `core` and `integrations`; one feature reaches another only
  through its service (routers also use the gate in `features/auth/deps.py`).
  Services never import FastAPI.
- Every model is listed in `app/registry.py`.
- No roles: authorization is by ownership, enforced on the server.
- The 42 API is reached only through `integrations/intra42/`, using the `42api`
  package from PyPI (no vendored copy).
- Required environment variables have no default: startup fails and names what
  is missing. Never hardcode secrets or domains.
- Aim for files of about 300 lines; this is a guideline, not a limit.
- Git: no Claude attribution in commits. Do not push unless asked.

## Private content repository
Materiale and Archivio live in a separate private repository (`GITHUB_REPO`).
Never read, clone or mirror its content. When a user-facing feature changes,
update `assets/archive/subject.en.md` and `subject.it.md` in
`~/Projects/42-studenti-assets` (only those files).

## Tests
`cd api && pytest` uses SQLite. Set `TEST_DATABASE_URL` to a PostgreSQL URL to
run the database tests there, including the concurrency ones (SQLite ignores
row locks). Each test creates and drops its own schema; still, use a throwaway
database.
