# ercluster: memory

The port of `~/Projects/42-studenti` is complete (19 steps, one commit each).

## Never tried for real
- OAuth login from the web.
- 42 calls (events, sign-up, profiles, stats): faked in tests.
- Push through a real push service.
- The real content repository (in-memory fake GitHub) and the inline PDF view.

## Notes for checks
- To build a copy of `web/`, call `node node_modules/next/dist/bin/next`
  directly: `pnpm` in a copy with symlinked `node_modules` makes it reinstall.
- After database changes, run the tests on PostgreSQL too (see CLAUDE.md).

## Old data
Copied on 2026-12-23 with `api/scripts/import_old_data.py` (all rows verified).
The old app was still the live one: run the script again when switching over. It
only adds new rows; edits and deletions made on the old side are not carried.

## Open points
- **Events:** `GET /events` no longer waits for the student's sign-ups (the web
  reads them from `/events/registrations`). The feed itself is still fetched from
  42 on demand: a cold or expired cache can be slow (a 524 was seen once in
  production). Refreshing it in the background is proposed, not done.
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
• Post, commenti e follow ve li ritrovate: basta rientrà co' "Accedi con 42"
• Se avevate l'app sur telefono, cancellate quella vecchia e installate la nova da ercluster.it
• Le notifiche vanno riattivate
• Sotto er cofano avemo rimesso in ordine tutto er codice

Se qualcosa nun va, scrivetelo qua sotto. Daje!
```
