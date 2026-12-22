# 12 — Register, log in, and a page only for logged-in users   ★★★

**Goal:** a visitor creates an account, logs in, and sees `/account`. Without a login, `/account` sends
them to `/login` and back again after it.
**Why it matters:** buying a ticket needs a logged-in user, so checkout builds on this.
**Roadmap:** Phase 0, the last one that needs code.

## How the page knows who is logged in
The session cookie is `HttpOnly`: JavaScript can't read it. So the page asks `GET /auth/me`, which
answers with the user or `401`. `useCurrentUser()` turns that into the user or `null`, and keeps it in
the cache under `CURRENT_USER_KEY`. Whoever changes that cache entry changes every page that uses it.

## What is ready (written by Claude)
- **The worked example:** `src/pages/auth/register-page.tsx` with `src/hooks/use-register.ts`. Read
  these two first.
- `src/hooks/use-current-user.ts`, `src/hooks/use-logout.ts`, `src/pages/account/account-page.tsx`.
- `src/services/auth.ts`, `apiPost()`, `src/components/ui/` (`TextField`, `Button`, `FormError`), the
  routes, and all tests.

## Your step
1. `src/hooks/use-login.ts`: `useLogin()`, a mutation around `login()`. On success, put the user into the
   cache.
2. `src/pages/auth/login-page.tsx`: heading `Log in`, fields `Email` and `Password`, button `Log in`, and
   the API's error message. After logging in, go to `/account`.
3. `src/components/protected-route.tsx`:

| State | What the user sees |
|---|---|
| still checking | `Loading…` |
| logged out | the login page |
| logged in | the page (`<Outlet />`) |

4. Last: remember where the user wanted to go, and go there after logging in.

**Think first:**
- Why put the user into the cache after logging in, instead of only changing the page?
- What would a logged-in user see for a moment if you skipped the "still checking" state?
- What should happen if `/auth/me` fails because the backend is down? That isn't "logged out".

## Decisions
- **Register doesn't log you in**; it goes to `/login`. That's how the API works today.
- **CSRF** (another website sending requests with your cookie), checked 2026-12-22: the cookie is
  `SameSite=Lax`, a form without the JSON content type gets `422`, other origins aren't allowed to send
  JSON, and no `GET` changes data. No CSRF token needed as long as all four stay true.

## Done when
- [x] Register, log in, `/account` and log out work in the browser.
- [x] `/account` without a login goes to `/login`, and back after logging in.
- [x] `make lint` and `make test` pass.

## Check yourself
```
make up
make web                       # http://localhost:5173/register
cd frontend && npm test; cd ..
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

- `use-logout.ts` already changes the cache after a mutation. Yours is almost the same.
- The login page is the register page with one field less and another hook.
</details>
<details><summary>Level 2: concept + docs</summary>

- [Mutations](https://tanstack.com/query/latest/docs/framework/react/guides/mutations): `mutate`,
  `isPending`, `error` and `onSuccess`.
- [Updates from mutation responses](https://tanstack.com/query/latest/docs/framework/react/guides/updates-from-mutation-responses):
  `setQueryData` with the answer of the mutation.
- React Router: [`Navigate`](https://reactrouter.com/api/components/Navigate) has a `state`,
  [`useLocation`](https://reactrouter.com/api/hooks/useLocation) reads it.
</details>

## Out of scope
- Logging in right after registering, "forgot password", a navigation bar.

## Notes
<!-- notes:start -->
Closed 2026-12-22 22:43
- ✅ `useLogin()`, the login page and `ProtectedRoute` written by Rahil, step 4 with example code from
  Claude. Register page, account page, log out, API functions and tests by Claude
- ✅ Tried in the browser by Rahil. `make lint` and `make test` pass (104 backend, 15 frontend)
- Learned: a failed background request leaves both `data` and `error` set, so check `error && !user`
- ⚠️ Backend gap: `POST /auth/register` accepts an empty username. The form doesn't
<!-- notes:end -->
