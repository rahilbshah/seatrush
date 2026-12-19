# 10c — Login and logout: `POST /auth/login`, `POST /auth/logout`   ★★★

**Goal:** a registered user logs in with email and password and gets a session cookie; the
session lives in Redis; logout deletes it so the cookie stops working at once.
**Why it matters:** this is ADR-0003 made real. "Ban a scalper *now*" only works if the
server, not the cookie, decides who is logged in. Login is also the most attacked endpoint
you'll own: its error messages and timing must not tell an attacker which emails exist.
**Roadmap:** "Register / login / logout / me, with argon2 password hashing and tests" (step 3 of 4).
**New dependencies:** none. Tests will use a real Redis container through
`testcontainers.community.redis`, which is already installed (checked in `.venv`).

## Done when
- [ ] `schemas/auth.py`: `LoginRequest` (email, password).
- [ ] `repositories/sessions.py`: create a session (key → user id, **with an expiry**), read
      it, delete it. Only Redis calls in here, no rules.
- [ ] `core/config.py`: the session lifetime is a setting, not a number in the code.
- [ ] `services/auth.py`: `login(...)`:
  - unknown email **and** wrong password both raise the same `AppError` subclass:
    **401**, `code = "INVALID_CREDENTIALS"`, same message;
  - an unknown email still runs a password check, so both failures take about the same time;
  - on success, a **new** random session ID (at least 64 bits; `secrets.token_urlsafe(32)`
    gives 256) is stored in Redis;
  - if the request already carried a session cookie, that old session is deleted (renewed
    after login, ADR-0003).
- [ ] `services/auth.py`: `logout(...)`: deletes the session from Redis. Logging out without
      a session is not an error.
- [ ] `routers/auth.py`:
  - `POST /auth/login` → **200** + `UserResponse` + `Set-Cookie`: `HttpOnly`,
    `SameSite=Lax` (set explicitly), `Secure` only when `environment == "production"`,
    `Max-Age` equal to the session lifetime;
  - `POST /auth/logout` → **204** and the cookie is cleared.
- [ ] (Claude) Tests against a real Redis: login works, wrong password and unknown email
      look identical, the old session is gone after a second login, logout kills the session.
- [ ] `make lint` (incl. import-linter) and `make test` pass.

## Decisions for you (pick before you start; defaults are fine)
1. **Session lifetime.** My opinion: one fixed lifetime of 24 hours, no idle timeout yet.
   OWASP gives 15–30 min idle for low-risk apps and quotes NIST's 24 h overall limit for
   AAL2 ([Session Management Cheat Sheet, "Session Expiration"](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#session-expiration)).
   An idle timeout means refreshing the expiry on every request, which fits better in 10d.
2. **Cookie name.** Any name works; `session_id` is clear.

## Your steps (bottom up, one per save)
1. Setting → 2. `repositories/sessions.py` → 3. `LoginRequest` → 4. service `login` →
5. router `login` → 6. service + router `logout`.

**Think first:**
- An attacker posts 10,000 emails with the password `x`. Your code returns early when the
  email is unknown, and runs argon2 (about 18 ms on this Mac, measured) when it exists. What can they learn from
  the response times alone? How do you make both paths cost the same?
- Someone plants a session ID in a victim's browser *before* the victim logs in (session
  fixation). If login keeps that ID, what does the attacker now have?
- A user clicks logout. You clear the cookie but forget Redis. Someone copied the cookie
  earlier. Are they logged out?

## Check yourself
```
make lint && make test
make up
# log in; -c saves the cookie, -i shows the Set-Cookie header
curl -si -c /tmp/sr.jar -X POST localhost:8000/auth/login -H 'content-type: application/json' \
  -d '{"email":"rahil@example.com","password":"correct horse battery"}'
docker compose exec redis redis-cli --scan --pattern 'session:*'   # your key (if that's your prefix)
docker compose exec redis redis-cli ttl session:<id>                # about 86400
curl -si -b /tmp/sr.jar -X POST localhost:8000/auth/logout          # 204
docker compose exec redis redis-cli exists session:<id>             # 0
# wrong password and unknown email -> the same 401 body
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Redis is just another store, like Postgres. The same layer rules apply: the router knows
about cookies, the service knows about rules, the repository knows about Redis keys.
</details>
<details><summary>Level 2: concept + docs</summary>

- Redis client in a route: `Annotated[Redis, Depends(get_redis)]` (`core/redis.py`).
  Setting a key with an expiry: `await redis.set(key, value, ex=seconds)`;
  `await redis.get(key)`, `await redis.delete(key)`. The client has
  `decode_responses=True`, so `get` returns `str | None`.
- Cookies: declare `response: Response` as a route parameter, then
  `response.set_cookie(key, value, max_age=..., httponly=True, secure=..., samesite="lax")`
  and `response.delete_cookie(key)`. Read one with `Annotated[str | None, Cookie()] = None`.
  [FastAPI: Response cookies](https://fastapi.tiangolo.com/advanced/response-cookies/) ·
  [FastAPI: Cookie parameters](https://fastapi.tiangolo.com/tutorial/cookie-params/)
- Generic login errors and equal timing:
  [OWASP Authentication Cheat Sheet, "Authentication Responses"](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#authentication-responses)
  ("Login failed; Invalid user ID or password.").
- Renewing the ID at login:
  [OWASP Session Management, "Renew the Session ID After Any Privilege Level Change"](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#renew-the-session-id-after-any-privilege-level-change).
</details>
<details><summary>Level 3: shape</summary>

```
core/config.py
  session_ttl_seconds: int = 60 * 60 * 24

repositories/sessions.py
  KEY = "session:{}"
  async def create(redis, session_id, user_id, ttl) -> None   # set with ex=ttl
  async def get_user_id(redis, session_id) -> str | None
  async def delete(redis, session_id) -> None

services/auth.py
  class InvalidCredentials(AppError): 401, "INVALID_CREDENTIALS"
  _DUMMY_HASH = a real argon2 hash of some throwaway string, made once
  async def login(db, redis, data, old_session_id) -> (User, session_id):
      user = await get_by_email(db, data.email)
      ok = await verify_password(data.password, user.password if user else _DUMMY_HASH)
      if user is None or not ok: raise InvalidCredentials(...)
      if old_session_id: delete it
      session_id = secrets.token_urlsafe(32)
      await sessions.create(redis, session_id, str(user.id), ttl)
      return user, session_id
  async def logout(redis, session_id | None) -> None

routers/auth.py
  @router.post("/login", response_model=UserResponse)
  async def login(body, response: Response, db=..., redis=..., session_id: Cookie = None):
      user, new_id = await auth_service.login(...)
      response.set_cookie(...)
      return UserResponse.model_validate(user)
  @router.post("/logout", status_code=204)
  async def logout(response: Response, redis=..., session_id: Cookie = None) -> None
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```python
async def login(
    db: AsyncSession, redis: Redis, body: LoginRequest, old_session_id: str | None
) -> tuple[User, str]:
    user = await get_by_email(db, data.email)
    hashed = user.password if user is not None else _DUMMY_HASH
    password_ok = await verify_password(data.password, hashed)
    if user is None or not password_ok:
        raise InvalidCredentials("Invalid email or password.")
    # TODO(Rahil): renew the session: drop the old one if there was one, make a new random
    # ID, store it in Redis with the lifetime from settings, and return (user, new ID).
```
</details>

## Out of scope (later tasks)
- `GET /auth/me` and a "who is logged in" dependency: **10d**.
- CSRF protection beyond `SameSite`. OWASP: "Treat `SameSite` as defense in depth against
  CSRF, not as a replacement for a CSRF token." Needed before the frontend sends real
  writes (task 12).
- Login rate limiting: Phase 6.

## Notes
<!-- notes:start -->
Updated 11:35 (watch mode) — **done**
**Status:**
- ✅ `schemas/auth.py`: `LoginRequest`; email lowercased; `max_length=128`, no minimum
- ✅ `core/config.py`: `session_ttl_seconds = 86400` (24 h; `SESSION_TTL_SECONDS` overrides it)
- ✅ `repositories/sessions.py`: `create` (with expiry), `get_user_id` (returns a `UUID`), `delete`
- ✅ `core/security.py`: `DUMMY_HASH`, a real argon2 hash made once at startup
- ✅ `services/auth.py`: `login`: one argon2 check on every request (unknown email uses
  `DUMMY_HASH`; measured 23.1 ms vs 20.8 ms, was 20 ms vs 0.02 ms), same 401 for both
  failures, old session deleted, new 256-bit ID stored; `logout` deletes the session if any
- ✅ `routers/auth.py`: `POST /auth/login` → 200 + `Set-Cookie: session_id=…; HttpOnly;
  Max-Age=86400; Path=/; SameSite=lax` (`Secure` in production); `POST /auth/logout` → 204,
  cookie cleared; `get_session_id_from_cookie` dependency
- ✅ Tests (Claude): real Redis container in `tests/conftest.py`; 6 new tests; each of 7
  deliberate bugs makes exactly 1 test fail
- ✅ `make lint` (ruff, format, mypy, import-linter) and `make test` (**37 passed**)
- ✅ Check yourself against the running stack: register 201 → login 200 + cookie, Redis TTL
  86400 → logout 204, key gone → wrong password and unknown email give the same 401 body

**Your own choices:** `get_user_id` returns a `UUID` (matches `create`); a cookie dependency
(`get_session_id_from_cookie`) that 10d's "who's logged in" check can reuse; the
`login_user` / `delete_session` aliases.

**Tests (Claude):** `tests/routers/test_auth.py`, `tests/services/test_auth.py`, `tests/conftest.py`.
<!-- notes:end -->
