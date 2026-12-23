---
name: web-feature
description: Use when adding, porting or styling frontend code in web/ (Next.js pages, components, themes, translations).
---

# Frontend feature

- Routes in `src/app/` only compose; logic lives in `src/features/<name>/`.
- Reuse `src/shared/ui/` before adding primitives.
- Six themes (`classic`, `hacker`, `classic-modern`, `hacker-modern`,
  `42-intra`, `42-intra-modern`) share token names. Use tokens, never raw
  colors; a new token needs a value in all six. References in `assets/`.
- Every string goes in `src/i18n/it/` and `src/i18n/en/`; themes never change text.
- API calls go through the feature's `api.ts`.

Verify: `cd web && pnpm typecheck && pnpm lint && pnpm build`, then check the
page in each theme and at mobile width.
