---
paths:
  - "apps/web/**"
---
<!-- last-reviewed: 2026-10-07 -->
# Component: web (app)

**Purpose:** the React SPA for fans and organizers.
**Stack:** React, TypeScript (strict), Vite, TanStack Query, React Router, Tailwind.

## Structure (feature-first, ADR-0002; full tree in `docs/PROJECT_STRUCTURE.md`)
```
apps/web/src/
  app/          routes, providers, router: composes features
  features/     auth, events, seat-map, checkout, tickets, organizer, ...
    <feature>/  api/ components/ hooks/ types/ utils/   (only what it needs)
  components/   shared UI only
  config/ hooks/ lib/ types/ utils/ testing/
```

## Rules
- Code flows shared → features → app. Features never import from other features;
  compose them in `src/app/`. Enforced by ESLint `import/no-restricted-paths`. (ADR-0002)
- Import files directly; no barrel `index.ts` files. *Why: they interfere with Vite tree
  shaking (bulletproof-react).* (ADR-0002)
- File names kebab-case (`seat-grid.tsx`); component names PascalCase.
- TypeScript `strict: true`; no `any` without a comment explaining why. (setup)
- All server data goes through TanStack Query hooks in `features/<feature>/api/`;
  no `fetch` inside components. (setup)
- API base URL comes from `import.meta.env.VITE_API_URL` via `src/config/`.
- Format money (paise → ₹) and dates (UTC → IST) only at display time, in one helper each.
- Never trust the client for prices or availability; the UI only displays what the API says.
- Handle loading, error and empty states for every query.
- From Phase 6: respect `Retry-After` on 429/503 and back off.

## Parameters
| Parameter | Value | Why / proven by |
|---|---|---|
| Default query staleTime | TBD | |

## Gotchas we've hit
- (none yet)
