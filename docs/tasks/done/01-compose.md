# 01 — Docker Compose: Postgres + Redis + backend, with health checks   ★

**Goal:** `docker compose up -d` starts Postgres, Redis and the backend, and all three
report **healthy**.
**Why it matters:** this is the local twin of production (RDS, ElastiCache, ECS). Health
checks and start order are exactly what an AWS load balancer and ECS rely on later.
**Roadmap:** "Docker Compose: api, web, postgres, redis, each with a health check"
(the frontend joins in task 11).
**New dependencies:** none (Docker images only).

## Done when
- [ ] `compose.yaml` at the repo root with three services: `postgres`, `redis`, `backend`.
- [ ] Images pinned to exact versions (Postgres 16.x, Redis 7.4.x), not `latest`.
- [ ] Every service has a `healthcheck`; `backend` starts only after the other two are healthy.
- [ ] Postgres data survives `docker compose down` + `up` (named volume).
- [ ] No passwords written in `compose.yaml`; values come from `.env`.
- [ ] `docker compose ps` shows all three `healthy`; `curl localhost:8000/healthz` → 200.

## Your steps
1. `cp .env.example .env` (Claude can't read `.env`; that's on purpose).
2. Create `compose.yaml` with this shape and fill the gaps:
   ```
   services:
     postgres:   image, environment from .env, port, volume, healthcheck
     redis:      image, port, healthcheck
     backend:    build from ./backend, env from .env, port 8000, depends_on (healthy), healthcheck
   volumes:
     <one named volume for Postgres data>
   ```
3. Think about one thing before you run it: `.env` says `DATABASE_URL=...@localhost:5432`.
   Inside the backend container, what is `localhost`?
4. `docker compose up -d --build`, then `docker compose ps` until everything is healthy.

## Check yourself
```
docker compose config --quiet && echo "compose file valid"
docker compose up -d --build
docker compose ps                         # STATUS column: healthy x3
curl -s -o /dev/null -w '%{http_code}\n' localhost:8000/healthz   # 200
docker compose down && docker compose up -d && docker compose ps  # data volume kept
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

The backend image is `python:slim`: it has no `curl`. What *does* it have that can make an
HTTP request?
</details>
<details><summary>Level 2: concept + docs</summary>

- `healthcheck` keys (`test`, `interval`, `timeout`, `retries`, `start_period`):
  [Compose services reference](https://docs.docker.com/reference/compose-file/services/#healthcheck)
- Start order with `depends_on` + `condition: service_healthy`:
  [Control startup order](https://docs.docker.com/compose/how-tos/startup-order/)
- Postgres env vars (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`) and tags:
  [postgres image](https://hub.docker.com/_/postgres) · Redis tags: [redis image](https://hub.docker.com/_/redis)
- Inside Compose, services reach each other by **service name** on a shared network.
</details>
<details><summary>Level 3: shape</summary>

```
postgres healthcheck:  run the image's own "is the server ready?" tool for your user/db
redis healthcheck:     ask the server to reply to a ping
backend healthcheck:   python one-liner that opens http://127.0.0.1:8000/healthz
backend environment:   override DATABASE_URL / REDIS_URL so the host is the service name
backend depends_on:    postgres + redis, each with condition: service_healthy
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```yaml
  postgres:
    image: postgres:16.x            # pick the exact tag from Docker Hub
    env_file: .env
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 10
  # TODO(Rahil): redis and backend follow the same pattern
```
(`$$` stops Compose from replacing the variable itself, so the shell inside the container
does it.)
</details>

## Notes
<!-- notes:start -->
Updated 17:25 (full check run by Claude)
**Status:**
- ✅ `compose.yaml` at the root with `postgres`, `redis`, `backend`
- ✅ Pinned: `postgres:16.11`, `redis:7.4.11`
- ✅ Healthchecks on all three; backend waits for `service_healthy`
- ✅ Volume `seatrush_postgres_data` kept after `down` + `up`
- ✅ No passwords in `compose.yaml`
- ✅ `docker compose ps`: healthy x3; `curl /healthz` → 200

All done. Next: `/review`, commit, move this file to `done/`.
<!-- notes:end -->
