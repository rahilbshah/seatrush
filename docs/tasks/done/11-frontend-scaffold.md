# 11 — Frontend scaffold: is the API up?   ★★

**Goal:** a page on http://localhost:5173 that asks `/healthz` and shows the answer.
**Why it matters:** the hook + page pair you write here is the form of every later page.
**Roadmap:** Phase 0, `frontend/`.

## What is ready (written by Claude)
- Vite, React 19, TypeScript 6.0 (strict), Tailwind, React Router, TanStack Query.
  TypeScript 7 is out, but `typescript-eslint` 8.77 only supports versions below 6.1.
- `vite.config.ts`: the browser calls `/api/...`, and Vite passes it on to the backend without `/api`.
- `src/services/api-client.ts`: `apiGet()`, with a timeout and an `ApiError` for our error shape.
- `src/services/health.ts`: `getHealth(signal)`.
- ESLint, including "imports only go down". `make web`, `make test`, `make lint` and a CI workflow.
- Tests: 2 for the API client (pass), 3 for the status page (pass when you're done).

## Your step
1. `src/hooks/use-health.ts`: write and export `useHealth()`, a TanStack Query hook around `getHealth`.
2. `src/pages/status/status-page.tsx`: use it, and show one of three things:

| State | On the page |
|---|---|
| loading | `Checking the API…` |
| error | `The API is not reachable.` and a button `Try again` |
| success | `The API is up.` |

The tests look for exactly these texts. The styling is up to you.

**Think first:**
- What does `useQuery` give back that tells you which of the three states you are in?
- `queryFn` receives a `signal`. What happens to the request if the user leaves the page?

## Done when
- [x] All three states work, and Try again asks the API again.
- [x] `make lint` and `make test` pass.
- [x] **Break it:** stop the backend, reload the page and watch. Why does the error take a few seconds?

## Check yourself
```
make up
make web                       # keep it running, open http://localhost:5173
cd frontend && npm test; cd ..
docker compose stop backend    # for "Break it"; start it again with: make up
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

A query needs two things: a name for the cache, and a function that fetches the data.
</details>
<details><summary>Level 2: concept + docs</summary>

- [Queries](https://tanstack.com/query/latest/docs/framework/react/guides/queries): `isPending`,
  `isError` and the data.
- [Query cancellation](https://tanstack.com/query/latest/docs/framework/react/guides/query-cancellation):
  passing `signal` on.
- [Query retries](https://tanstack.com/query/latest/docs/framework/react/guides/query-retries): for
  "Break it".
</details>

## Out of scope
- Login and register pages (task 12). The frontend in Docker or on AWS (D8).

## Notes
<!-- notes:start -->
Closed 2026-12-22 22:08
- ✅ `useHealth()` and the status page written by Rahil; scaffold, API client, tests and CI by Claude
- ✅ `make lint` and `make test` pass (104 backend, 5 frontend)
- ✅ "Break it": the error takes about 7 seconds, because TanStack Query retries 3 times and waits 1, 2
  and 4 seconds in between
- ⚠️ `.github/workflows/frontend.yml` hasn't run yet: nothing is pushed
<!-- notes:end -->
