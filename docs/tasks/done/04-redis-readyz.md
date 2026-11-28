# 04 — Redis client; `/readyz` checks Redis; the "Break it" experiment   ★★

**Goal:** the backend has one async Redis client, and `/readyz` answers 200 only when
**both** Postgres and Redis answer. Then you break things on purpose and write down
what happened.
**Why it matters:** later phases put seat holds, rate limits and the waiting room in
Redis. If Redis is down, this instance can't serve bookings, so it must leave the load
balancer, exactly like with Postgres.
**Roadmap:** "`/healthz` (liveness) and `/readyz` (readiness: checks DB and Redis)" and
the Phase 0 **Break it** experiment.
**New dependencies:** `redis` (redis-py 8.2.0, latest on PyPI 2026-11-30). Say yes in chat
before Claude runs `uv add redis`.

## Done when
- [ ] `core/redis.py` creates **one** async Redis client from `settings.redis_url`, with
      explicit timeouts, and a FastAPI dependency that returns it.
- [ ] `/readyz` checks Postgres **and** Redis. 200 when both answer; 503 when either
      fails or is slow. The body never contains error text.
- [ ] The Redis client is closed when the app shuts down (next to `engine.dispose()`).
- [ ] The app still starts when Redis is down (same as you did for Postgres).
- [ ] `make lint` and `make test` pass. (Claude writes the tests.)
- [ ] **Break it:** answers to the 4 questions below, written in this file.

## Your steps
1. Claude runs `uv add redis` (after your yes).
2. `core/redis.py`: client + dependency.
3. `routers/health.py`: add the Redis check to `/readyz`.
4. `main.py`: close the client in `lifespan`.
5. `make up`, then the Break it experiment.

Think first: should `/readyz` check Postgres and Redis one after the other, or both at
the same time? What's the worst-case response time in each case?

## Break it (write your answers here)
With `make up` running, stop one service at a time (`docker compose stop postgres`, then
`docker compose start postgres` and do the same with `redis`). For each, call
`/healthz`, `/readyz` and look at `docker compose ps`.
1. What do `/healthz` and `/readyz` return, and how fast?
2. Does `docker compose ps` still show the backend as `healthy`? Why?
3. What does a load balancer do with each answer? Is that what you want?
4. After you start the service again, does `/readyz` recover without restarting the backend?

Answers:
1. Stopping Postgres or Redis: `/healthz` stays `ok`; `/readyz` says `unready`. (Rahil, 2026-11-30)
2. Yes, the backend stays `healthy`, because its Compose healthcheck calls `/healthz`,
   which doesn't check Postgres or Redis. (Rahil)
3. On a 503 from `/readyz` the load balancer stops sending traffic to this backend; it
   doesn't restart it. The backend itself is fine, only a dependency is down, so a restart
   wouldn't fix anything. Using `/readyz` as the healthcheck would restart the backend for
   no reason whenever Postgres or Redis fails. With several servers, the right move is to
   stop routing traffic, not restart. (Rahil)
4. Yes: after `docker compose start redis`, `/readyz` went back to `ready` 200 by itself.
   The backend was never restarted (`restarts=0`). (Rahil, 2026-11-30)

## Check yourself
```
make lint && make test
make up
curl -s -w ' %{http_code}\n' localhost:8000/readyz      # ready 200
docker compose stop redis
curl -s -w ' %{http_code} %{time_total}s\n' localhost:8000/readyz   # 503, fast
docker compose start redis
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

You've already built this once for Postgres. Which parts of `core/database.py` and
`/readyz` can you copy the *shape* of?
</details>
<details><summary>Level 2: concept + docs</summary>

- Async client from a URL: `import redis.asyncio as redis`, then `redis.from_url(url, ...)`.
  It's a normal function, not `async`. It creates a connection pool for you.
- Timeouts: `socket_connect_timeout` and `socket_timeout` (both default to 5 s in 8.2).
- Close it with `await client.aclose()`; asyncio has no automatic cleanup.
- Check it with `await client.ping()`.
- Docs: [asyncio examples](https://redis.readthedocs.io/en/stable/examples/asyncio_examples.html) ·
  [connections](https://redis.readthedocs.io/en/stable/connections.html)
- Running two checks at once: [`asyncio.gather`](https://docs.python.org/3.13/library/asyncio-task.html#asyncio.gather)
</details>
<details><summary>Level 3: shape</summary>

```
core/redis.py
  client = redis.from_url(settings.redis_url, connect timeout, socket timeout)
  def get_redis() -> the client

routers/health.py  /readyz
  check_postgres(session) -> bool   (your existing code, moved into a helper)
  check_redis(client)     -> bool   (ping inside the same timeout, catch its errors)
  both = run them (one after the other, or together)
  503 {"status": "unready"} if any is False, else {"status": "ready"}

main.py lifespan
  yield; await engine.dispose(); await client.aclose()
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```python
async def check_redis(client: Redis) -> bool:
    try:
        async with asyncio.timeout(READINESS_TIMEOUT_S):
            # TODO(Rahil): ask Redis if it's alive
            ...
    except (RedisError, OSError, TimeoutError):
        logger.warning("Readiness check failed: redis unreachable", exc_info=True)
        return False
    return True
```
</details>

## Notes
<!-- notes:start -->
Updated 14:32 (watch mode)
**Status:**
- ✅ `core/redis.py`: async client, `from_url`, timeouts, factory + dependency
- ✅ `/readyz` checks Postgres and Redis; `redis.RedisError` caught → 503, no error text
- ✅ Client closed on shutdown with `aclose()`
- ✅ App starts and shuts down cleanly with Redis and Postgres both down
- ✅ `make lint` clean / ✅ `make test`: 11 pass
- ✅ Break it: 4 answers written

All done. Committed by Claude.
<!-- notes:end -->
