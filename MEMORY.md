# ercluster: memory

Port of `~/Projects/42-studenti`, one commit per step, stopping after each.
Baseline of the old project: 264 API tests; web typecheck, lint and build clean.

Done: skeleton (1), API core (2), 42 integration (3), whole database schema and
initial migration (planned as 11), login and users (4).
Posts, comments, likes and search (5) are done.
Polls, attendance and realtime (6) are done.
Events (7) are done (never tried against the real 42).
Students, leaderboards, profiles and follows (8) are done.
Notifications and push (9) are done.
Content (10) is done: the whole API is ported.
Web skeleton (12) is done: env check, metadata, security headers, preview cards
generated from code.
Themes and i18n (13) are done; the key `unofficial` is now `community`.
Login, layout, navigation and PWA (14) are done, including `/menu`,
`/impostazioni`, `/about` and the 404 page. The real OAuth login from the web is
still to be tried.
Board (15) is done: feed, post page, comments, polls, live updates; tried end to
end against the API on a throwaway database with two fake students. The event
dialog (`features/events`) came along for the sidebar, so 16 only adds the
events page. Live-event rules live in `features/board/live.ts`.
Events, students, leaderboards and profiles (16) are done, tried end to end with
the 42 calls faked; never tried against the real 42.
To build a copy of `web/` for checks, call `node node_modules/next/dist/bin/next`
directly: `pnpm` in a copy with symlinked `node_modules` makes it reinstall.
Notifications and push (17) are done; push tried with a faked browser
subscription and faked sending, never with a real push service.
Open: events could be refreshed in the background and sign-ups answered from the
database (proposed; the user chose to leave it as it is for now).
Next: web (18), docs (19).
For the web port: content moved from `/github/*` to `/content/*`; status has no
`configured` (always on), entries have no `sha`, `github_url`, `raw_url`.
push messages link to `/u/{login}` and `/post/{id}`.
post type is `poll` (was `sondaggio`); live events carry no
viewer flags, so the client derives is_mine and keeps its own liked/joined/voted.
On `post.updated` keep `voted_by_me` too, and let the HTTP answer of a new post
replace the card if the live echo arrived first.
`GET /events` and attendees are browser-cached (60s): after signing up, refetch
with `cache: "no-store"`.
Migration and tests verified on PostgreSQL 18 (also run them there after database
changes: see CLAUDE.md).

## Open points
- **Cloudflare:** `42api` 0.1.6 sends httpx's default User-Agent, which
  api.intra.42.fr may reject with 403 from datacenter IPs. Events, profiles,
  stats and sign-up go through it; OAuth uses our own User-Agent and is fine.
  Solve before deploying.
- **42 quota:** `GET /profile/{login}` has no rate limit (as in the old app), and
  every new login costs two 42 calls.

## Reminder for the user (asked 2026-12-23)

At the end of the port, remind them to publish this on the board (category
`off_topic`), only once ercluster.it is online with the whole site.

Title: `Se chiamamo ercluster: nome novo, casa nova`

```
Bella regà!

42 Studenti cambia nome: da mo' semo ercluster. Siamo una community di Roma.

Che cambia:
• Nome novo: ercluster
• Indirizzo novo: https://ercluster.it
• Se riparte da zero: rientrate co' "Accedi con 42". Post, commenti e follow der vecchio sito nun ce stanno più, e li vecchi link nun funzionano.
• Se avevate l'app sur telefono, cancellate quella vecchia e installate la nova da ercluster.it
• Le notifiche vanno riattivate
• Sotto er cofano avemo rimesso in ordine tutto er codice

Se qualcosa nun va, scrivetelo qua sotto. Daje!
```
