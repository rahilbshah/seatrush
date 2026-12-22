---
paths:
  - "frontend/**"
---
<!-- last-reviewed: 2026-12-22 -->
# Component: frontend (app)

**Purpose:** the React SPA for fans and organizers.
**Stack:** React, TypeScript (strict), Vite, TanStack Query, React Router, Tailwind.

## Structure (by type, ADR-0002; full tree in `docs/PROJECT_STRUCTURE.md`)
```
frontend/src/
  main.tsx · router.tsx   entry point, providers, routes
  pages/        one folder per area: pages/events/, pages/checkout/, pages/organizer/, ...
  components/   reusable UI: components/seat-map/, components/ui/, ...
  hooks/        TanStack Query hooks and other hooks: use-events.ts, ...
  services/     API calls: events.ts, orders.ts, api-client.ts
  types/ · lib/ (formatting, config) · testing/
```

## Rules
- Imports only go down: pages → components/hooks → services → types/lib. Components
  never import pages. Enforced by ESLint `import-x/no-restricted-paths`. (ADR-0002)
- Import files directly; no barrel `index.ts` files. *Why: they interfere with Vite tree
  shaking (bulletproof-react).* (ADR-0002)
- File names kebab-case (`seat-grid.tsx`); component names PascalCase. (setup)
- TypeScript `strict: true`; no `any` without a comment explaining why. (setup)
- All server data goes through TanStack Query hooks in `hooks/`, which call `services/`;
  no `fetch` inside components or pages. (setup)
- API base URL comes from `import.meta.env.VITE_API_URL` via `src/lib/config.ts`. (setup)
- The browser calls `/api/...`; locally, Vite's proxy passes it on to the backend without `/api`. *Why:
  no CORS setup, the session cookie just works, and page paths never clash with API paths.* (task 11)
- Format money (paise → ₹) and dates (UTC → IST) only at display time, in one helper each. (setup)
- Never trust the client for prices or availability; the UI only displays what the API says. (setup)
- Handle loading, error and empty states for every query. (setup)
- From Phase 6: respect `Retry-After` on 429/503 and back off. (setup)

## Parameters
| Parameter | Value | Why / proven by |
|---|---|---|
| Default query staleTime | TBD | |

## Gotchas we've hit
- (none yet)
