# 10a — Password hashing with argon2 (`core/security.py`)   ★★

**Goal:** two functions the rest of auth will use: `hash_password(plain) -> hash` and
`verify_password(plain, hash) -> bool`, using argon2, without blocking the server.
**Why it matters:** passwords are never stored, only hashes (ADR-0003). argon2 is slow on
purpose so stolen hashes are expensive to crack. Measured on your Mac: **~18 ms of CPU per
hash and per verify**. In an async server, 18 ms of blocking CPU freezes *every* request on
that process. At the Phase 6 login spike that's an outage.
**Roadmap:** "Register / login / logout / me, with argon2 password hashing and tests" (step 1 of 4).
**New dependencies:** `pwdlib[argon2]` 0.4.2 (added by Claude 2026-12-17, Rahil chose it).

## Done when
- [ ] `backend/seatrush/core/security.py` has `hash_password` and `verify_password`.
- [ ] Both are `async def` and run the argon2 work **in a worker thread**, not on the event loop.
- [ ] One `PasswordHash` object for the whole module (not a new one per call).
- [ ] `verify_password` returns `False` for a wrong password (no exception).
- [ ] `make lint` and `make test` pass. (Claude writes the tests after your save.)

## Your steps
1. Create `backend/seatrush/core/security.py`.
2. Make one module-level hasher (see Hint 2 for the exact name).
3. Write the two functions; push the CPU work to a thread.

**Think first:** your backend rule says "never call blocking I/O inside a request handler".
argon2 isn't I/O; it's CPU. Does the same problem apply? What happens to the other 50
requests waiting on this process during those 18 ms?

## Check yourself
```
cd backend && uv run python -c "import asyncio; from seatrush.core.security import hash_password, verify_password; h = asyncio.run(hash_password('pw')); print(h[:20], asyncio.run(verify_password('pw', h)), asyncio.run(verify_password('x', h)))"
make lint && make test
```
Expected: `$argon2id$v=19$m=655 True False`

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

`async def` alone doesn't make CPU work non-blocking. Something has to move the work off the
event loop.
</details>
<details><summary>Level 2: concept + docs</summary>

- pwdlib, checked in the installed 0.4.2: `PasswordHash.recommended()` returns a hasher
  using `Argon2Hasher`; it has `.hash(password)` and `.verify(password, hash) -> bool`.
  [FastAPI: password hashing with pwdlib](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
- Running a normal (sync) function in a worker thread from async code:
  `await anyio.to_thread.run_sync(func, *args)`. anyio is already installed (FastAPI uses it).
  [anyio: running functions in worker threads](https://anyio.readthedocs.io/en/stable/threads.html)
</details>
<details><summary>Level 3: shape</summary>

```
_hasher = the recommended PasswordHash

async def hash_password(plain: str) -> str:
    return await <run _hasher.hash in a thread, with plain>

async def verify_password(plain: str, hashed: str) -> bool:
    return await <run _hasher.verify in a thread, with plain and hashed>
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```python
import anyio.to_thread
from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()


async def hash_password(plain: str) -> str:
    return await anyio.to_thread.run_sync(_hasher.hash, plain)


async def verify_password(plain: str, hashed: str) -> bool:
    # TODO(Rahil): same idea, with _hasher.verify
    ...
```
</details>

## Notes
<!-- notes:start -->
Updated 2026-12-17 (watch mode)
**Status:**
- ✅ `core/security.py`: typed `async` `hash_password` / `verify_password`
- ✅ argon2 work runs in a worker thread (proven by the event-loop test)
- ✅ one module-level `PasswordHash` · ✅ wrong password → `False`
- ✅ `make lint` (incl. import-linter) · ✅ `make test`: 20 passed

All done. Committed by Claude.
<!-- notes:end -->
