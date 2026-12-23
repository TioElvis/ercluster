# ercluster

The web app of a student community in Rome (42 Roma campus): *code, peer learning
and a beer after the push.* The UI defaults to Italian with Roman slang
(*romanesco*) and can be switched to English. Login is **42 OAuth2**, open to
students of one campus only. There are no admin roles.

## Features

| Section | What it does |
|---------|--------------|
| **Bacheca** (board) | Posts with categories, search, likes, comments, polls and sign-up lists, updated live over WebSocket |
| **Eventi** (events) | Upcoming official 42 campus events, with sign-up and cancellation on the 42 Intra and the list of attendees |
| **Studenti** / **Classifiche** | Student search, profiles, follows and leaderboards |
| **Materiale** / **Archivio** | Browse, preview and upload files stored in a private GitHub repository |
| **Staff** | Contact form that opens a pre-filled email |
| **Club** | Coming soon |

Students also get in-app and browser notifications, with their own settings. The
app can be installed as a PWA and comes with six themes.

## Stack

| Part | Technology |
|------|------------|
| `api/` (port 9000) | Python, FastAPI, async SQLAlchemy 2, Alembic, Pydantic 2, JWT in an httpOnly cookie, [`42api`](https://pypi.org/project/42api/) |
| `web/` (port 3000) | Next.js 15 (App Router), React 19, strict TypeScript, Tailwind CSS 4 |
| Database | PostgreSQL, SQLite in tests |

## Layout

```
api/app/core/            config, database, security, errors, middleware
api/app/integrations/    intra42/, github/
api/app/features/<name>/ router, service, models, schemas
api/alembic/             database migrations
api/tests/               pytest suite
web/src/app/             routes only
web/src/features/<name>/ components, API calls, types
web/src/shared/          ui, layout, lib, providers
web/src/i18n/            Italian and English texts
web/src/styles/          global styles and themes
assets/                  design references for the themes
```

## Prerequisites

- Python 3.11+ (tried with 3.14)
- Node.js 18.18+ (tried with 26) and pnpm
- A PostgreSQL database
- A [42 application](https://profile.intra.42.fr/oauth/applications) with the
  scopes `public` and `profile`, and redirect URI
  `http://localhost:9000/auth/callback`
- A private GitHub repository for Materiale and Archivio, with a token that can
  read and write its contents

## API setup

```bash
cd api
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock   # or requirements.txt for the top-level pins only

cp .env.example .env               # fill in the values
alembic upgrade head               # create the tables
uvicorn app.main:app --reload --port 9000
```

[`api/.env.example`](api/.env.example) documents every variable. The API refuses
to start, naming what is missing, if a required one is empty.

The API runs on <http://localhost:9000>. `/health` tells whether it is up, and the
interactive docs are at `/docs` (disabled in production).

Browser notifications are optional. To turn them on, create a key pair with
`python scripts/generate_vapid_keys.py` and set the three `VAPID_*` variables.

## Web setup

```bash
cd web
pnpm install
cp .env.example .env.local         # fill in the values
pnpm dev                           # http://localhost:3000
```

All three variables in [`web/.env.example`](web/.env.example) are required.
`NEXT_PUBLIC_*` values are written into the bundle: set the production ones before
`pnpm build`.

## Tests and checks

```bash
# in api/, with the virtualenv active
pytest

# in web/
pnpm lint
pnpm typecheck
pnpm build
```

`pytest` uses SQLite. To run the database tests on PostgreSQL too, including the
concurrency ones, set `TEST_DATABASE_URL` to a throwaway database.

## How it works

### Login

1. The web app shows the login window until `GET /me` succeeds.
2. `GET /auth/login` sends the student to the 42 authorization page.
3. The callback checks the `state` value, exchanges the code, reads the 42
   profile and rejects accounts from other campuses.
4. The API saves the user and sets its own session JWT in an httpOnly cookie. 42
   tokens never reach the browser: they are stored encrypted, so the app can sign
   students up to events.

If the API is asleep (free hosting), the web app shows a wake-up screen and
retries until the server answers.

### Materiale and Archivio

Their content lives in a separate private repository and is never copied into
this one. The API lists it through GitHub and passes file contents through memory.
Uploads are direct commits. Materiale is open to logged-in students, and only the
student who added a file can replace or delete it (a folder, only if they added
everything inside). Archivio changes are limited to `GITHUB_SPECIAL_USERS`.

## Deployment

- Set `ENV=production` and `COOKIE_SECURE=true`. In production the API also
  requires a `JWT_SECRET` of at least 32 characters.
- `FRONTEND_URL` is the public address of the web app, `FORTY_TWO_CALLBACK_URL`
  is `<api address>/auth/callback` and must be registered on the 42 application.
- Put the web app and the API on the same site (for example `example.org` and
  `api.example.org`), so the session cookie works with `COOKIE_SAMESITE=lax`.
- Set `TRUSTED_PROXY_HOPS` to the number of proxies in front of the API: rate
  limits are per IP.
- Run **one** API process: live updates and rate limits are kept in memory.
- Before going live, check that the 42 API accepts requests from the server: it
  may answer 403 to the default User-Agent of `42api` from datacenter addresses.

Never commit `.env` files.
