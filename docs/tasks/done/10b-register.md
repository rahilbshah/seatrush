# 10b — Register: `POST /auth/register`   ★★★

**Goal:** a new user can sign up with username, email and password; the password is stored
only as an argon2 hash; a second sign-up with the same email gets **409**.
**Why it matters:** this is the first request that goes through **all four layers**
(router → service → repository → model). The same shape carries bookings in Phase 1, so
getting the layers right here is the practice. Duplicate email is also your first
concurrency bug: two sign-ups at the same instant can both pass a "does it exist?" check.
**Roadmap:** "Register / login / logout / me, with argon2 password hashing and tests" (step 2 of 4).
**New dependencies:** `email-validator` 2.4.0 (via `pydantic[email]`), *only if you use
`EmailStr`*; checked: `EmailStr` fails without it ("email-validator is not installed").
Claude asks before adding.

## Done when
- [ ] `schemas/auth.py`: `RegisterRequest` (username, email, password with a minimum length)
      and `UserResponse` (id, username, email, created_at), **never** the password.
- [ ] `repositories/users.py`: find a user by email; add a user. **No commit** in here.
- [ ] `services/auth.py`: `register(...)`: check the email, hash the password
      (`core/security.py`), save, **commit**. A taken email raises an `AppError` subclass
      with `status_code = 409` and `code = "EMAIL_TAKEN"` (`core/errors.py`).
- [ ] `routers/auth.py`: `POST /auth/register` → **201** + `UserResponse`. Router only
      translates HTTP; no SQL, no rules.
- [ ] Router included in `main.py`.
- [ ] Two sign-ups with the same email **at the same time** still give one 201 and one 409,
      not a 500. (Claude writes this test.)
- [ ] `make lint` (incl. import-linter) and `make test` pass.

## Your steps (one layer per save, bottom up)
1. Repository → 2. Service → 3. Schemas → 4. Router → 5. `main.py`.
After each save, the Notes tell you what passes.

**Think first (the concurrency question):** the service checks "is this email taken?" and
then inserts. Two requests arrive within 1 ms, both check, both see "free", both insert.
What stops a duplicate? (Look at your `users` table.) And what does that look like to the
second request if you don't handle it?

## Check yourself
```
make lint && make test
make up
curl -s -X POST localhost:8000/auth/register -H 'content-type: application/json' \
  -d '{"username":"rahil","email":"rahil@example.com","password":"correct horse battery"}' -w ' %{http_code}\n'
# again with the same email -> 409 {"error": {"code": "EMAIL_TAKEN", ...}}
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Each layer has one job. If a line in your router mentions `select(` or hashes a password,
it's in the wrong file.
</details>
<details><summary>Level 2: concept + docs</summary>

- Your rules: services own transactions, repositories never commit
  (`.claude/rules/components/backend.md`). Errors: subclass `AppError` (`core/errors.py`).
- Status code and response model on the route:
  [FastAPI: response model](https://fastapi.tiangolo.com/tutorial/response-model/)
- Reading from a SQLAlchemy model into a Pydantic schema: `model_config =
  ConfigDict(from_attributes=True)`, then `UserResponse.model_validate(user)`.
  [Pydantic: ConfigDict.from_attributes](https://docs.pydantic.dev/latest/api/config/#pydantic.config.ConfigDict.from_attributes)
- The unique index on `users.email` is the real guarantee; a duplicate insert raises
  `sqlalchemy.exc.IntegrityError` at flush/commit.
</details>
<details><summary>Level 3: shape</summary>

```
repositories/users.py
  async def get_by_email(session, email) -> User | None   # select ... where email = ...
  def add(session, user) -> None                          # session.add(user)

services/auth.py
  class EmailTaken(AppError): 409, "EMAIL_TAKEN"
  async def register(session, data) -> User:
      if await get_by_email(...): raise EmailTaken(...)
      user = User(..., password=await hash_password(data.password))
      add(session, user)
      try: await session.commit()
      except IntegrityError: rollback, raise EmailTaken   # the race
      return user

routers/auth.py
  router = APIRouter(prefix="/auth", tags=["auth"])
  @router.post("/register", status_code=201, response_model=UserResponse)
  async def register(body, session=Depends(get_db)) -> ...: call the service
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```python
async def register(session: AsyncSession, data: RegisterRequest) -> User:
    if await users.get_by_email(session, data.email) is not None:
        raise EmailTaken("This email is already registered.")
    user = User(
        username=data.username,
        email=data.email,
        password=await hash_password(data.password),
    )
    users.add(session, user)
    # TODO(Rahil): commit; if two requests raced past the check above, the unique index
    # makes the commit fail. Turn that failure into EmailTaken too.
    return user
```
</details>

## Notes
<!-- notes:start -->
Updated 22:06 (watch mode) — **done**
**Status:**
- ✅ `schemas/auth.py`: `RegisterRequest` validates email (lowercased) and password (8–128);
  `UserResponse` reads from the model and never has the password
- ✅ `repositories/users.py`: `get_by_email`, `get_by_username`, `add`; no commit
- ✅ `services/auth.py`: up-front checks → `EmailTaken` / `UsernameTaken` (409); argon2 hash;
  commit; the race → rollback, re-check, the right 409, or re-raise when unexplained
- ✅ `routers/auth.py`: `POST /auth/register` → 201 `UserResponse`; no `try`, no SQL
- ✅ Router included in `main.py`
- ✅ Concurrent duplicate sign-up → one 201 + one 409 (fails 3/3 runs without the race handling)
- ✅ `make lint` (ruff, format, mypy, import-linter) and `make test` (31 passed)

**Beyond "Done when" (Rahil's own additions):** lowercase emails, `UsernameTaken`, re-checking
after rollback to report the right conflict.

**Tests (Claude):** `tests/routers/test_auth.py`, `tests/services/test_auth.py`.
<!-- notes:end -->
