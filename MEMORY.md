# ercluster: memory

Port of `~/Projects/42-studenti`, one commit per step, stopping after each.
Baseline of the old project: 264 API tests; web typecheck, lint and build clean.

Done: skeleton (1), API core (2), 42 integration (3), whole database schema and
initial migration (planned as 11), login and users (4).
Posts, comments, likes and search (5) are done.
Next: polls and realtime (6), other features (7-10), web (12-18), docs (19).
Still to hook into the post routes: broadcasts (6), notifications and push (9).
The migration has not been run on a real PostgreSQL yet.

## Open points
- **Cloudflare:** `42api` 0.1.6 sends httpx's default User-Agent, which
  api.intra.42.fr may reject with 403 from datacenter IPs. Events, profiles,
  stats and sign-up go through it; OAuth uses our own User-Agent and is fine.
  Solve before deploying.
