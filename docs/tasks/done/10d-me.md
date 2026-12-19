# 10d — Who's logged in: `GET /auth/me`   ★★

**Goal:** a request with a valid session cookie gets its user back; anything else gets
**401**. Built as a reusable "current user" dependency, so every protected route in Phase 1
(orders, tickets) is one parameter away.
**Why it matters:** this is where ADR-0003 pays off. Each request looks the session up in
Redis, so deleting the key (logout, a ban) locks the user out on the very next request.
It's also the check every booking request will run during a drop, so it must be cheap and
must never return the wrong user.
**Roadmap:** "Register / login / logout / me, with argon2 password hashing and tests" (step 4 of 4:
this finishes the roadmap line).
**New dependencies:** none.

## Done when
- [ ] `repositories/users.py`: find a user by id.
- [ ] `services/auth.py`: `get_current_user(...)` takes the session ID (or `None`) and returns
      the `User`, or raises **one** `AppError` subclass: **401**, `code = "NOT_AUTHENTICATED"`,
      same message for every case:
  - no cookie;
  - a session ID that isn't in Redis (made up, logged out, expired, or deleted by a ban);
  - a session whose user no longer exists.
- [ ] `routers/auth.py`: a dependency that reads the cookie and calls the service, and
      `GET /auth/me` → **200** + `UserResponse`, using that dependency.
- [ ] (Claude) Tests: logged in → 200 with the right user; no cookie / made-up cookie /
      after logout / Redis key deleted (the "ban") / user deleted → 401.
- [ ] `make lint` and `make test` pass.

## Your steps
1. `get_by_id` → 2. service `get_current_user` → 3. router dependency → 4. `GET /auth/me`.

**Think first:**
- Your `get_session_id_from_cookie` already reads the cookie. What does the new dependency add
  on top of it, and why should the *service* decide "not logged in", not the router?
- A user is deleted, but their session key still has 20 hours left. What should `/me` return?
  Is there anything worth cleaning up at that moment?
- Should `/me` push the session's expiry forward (a sliding expiry)? You chose a fixed 24 h in
  10c. Keep that unless you have a reason; if you change it, it's a parameter change in
  `backend.md`.

## Check yourself
```
make lint && make test
make up
# log in (saves the cookie), then:
curl -s -b /tmp/sr.jar localhost:8000/auth/me -w ' %{http_code}\n'           # 200 + you
curl -s localhost:8000/auth/me -w ' %{http_code}\n'                           # 401
docker compose exec redis redis-cli del session:<id>                          # "ban"
curl -s -b /tmp/sr.jar localhost:8000/auth/me -w ' %{http_code}\n'           # 401 at once
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

You already have every piece: the cookie dependency, `sessions.get_user_id`, and a users
repository. This task is mostly wiring them together in the right layers.
</details>
<details><summary>Level 2: concept + docs</summary>

- Dependencies can use other dependencies; FastAPI resolves the chain for you:
  [FastAPI: Sub-dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/sub-dependencies/).
- Loading a row by primary key: `await db.get(User, user_id)` returns the `User` or `None`
  ([SQLAlchemy: `AsyncSession.get`](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#sqlalchemy.ext.asyncio.AsyncSession.get)).
- A type alias keeps routes short: `CurrentUser = Annotated[User, Depends(...)]`, then
  `async def me(user: CurrentUser)`.
</details>
<details><summary>Level 3: shape</summary>

```
repositories/users.py
  async def get_by_id(db, user_id) -> User | None        # db.get(User, user_id)

services/auth.py
  class NotAuthenticated(AppError): 401, "NOT_AUTHENTICATED"
  async def get_current_user(db, redis, session_id | None) -> User:
      if session_id is None: raise NotAuthenticated
      user_id = await sessions.get_user_id(redis, session_id)
      if user_id is None: raise NotAuthenticated
      user = await get_by_id(db, user_id)
      if user is None: (optionally delete the stale session) raise NotAuthenticated
      return user

routers/auth.py
  async def current_user(db=..., redis=..., session_id=Depends(get_session_id_from_cookie)) -> User:
      return await get_current_user(db, redis, session_id)
  CurrentUser = Annotated[User, Depends(current_user)]

  @router.get("/me", response_model=UserResponse)
  async def me(user: CurrentUser) -> UserResponse
```
</details>

## Out of scope (later tasks)
- Moving `CurrentUser` to a shared place for other routers: when Phase 1's first protected
  route needs it.
- CSRF protection beyond `SameSite`: before task 12.
- "Log out everywhere" (a per-user set of session IDs): not needed yet.

## Notes
<!-- notes:start -->
Updated 11:58 (watch mode) — **done**
**Status:**
- ✅ `repositories/users.py`: `get_by_id(db, user_id: UUID)`
- ✅ `services/auth.py`: `NotAuthenticated` (401) and `get_current_user`: no cookie, unknown or
  expired session, deleted user → the same "Not logged in."; a deleted user's leftover
  session is deleted too (your addition)
- ✅ `routers/auth.py`: `current_user` dependency + `CurrentUser` alias (built on
  `get_session_id_from_cookie`); `GET /auth/me` is `async def me(user: CurrentUser)`
- ✅ Tests (Claude): 6 new in `tests/routers/test_auth.py`; removing the leftover-session
  cleanup makes 1 fail
- ✅ `make lint` and `make test` (**43 passed**)
- ✅ Check yourself against the running stack: login → `/me` 200 with the user; no cookie →
  401 `NOT_AUTHENTICATED`; `redis-cli del session:<id>` → the same cookie gets 401 at once

**Your own choices:** one message for all 401s; deleting the dead session; the helpers grouped
at the top of the router.

**Roadmap:** "Register / login / logout / me, with argon2 password hashing and tests" is done.
<!-- notes:end -->
