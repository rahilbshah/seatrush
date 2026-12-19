# 13 — Production server mode: the image runs safely by default   ★★

**Goal:** the Docker image starts the API the way a server should (several Uvicorn worker
processes, no file watching), and `compose.yaml` holds only what every environment shares.
Everything that is "just for my laptop" moves to `compose.override.yaml`.
**Why it matters:** this image is what the AWS test server will run. Today its `CMD` uses
`--reload`, a development tool that watches files and runs a single process. An image should
be safe if someone runs it with no extra settings, and local conveniences belong in local config.
**Roadmap:** prerequisite for the first deploy (board row 13, "before first deploy").
**New dependencies:** none. Decided 2026-12-19: **`uvicorn --workers`, not Gunicorn**.
FastAPI's [Server Workers](https://fastapi.tiangolo.com/deployment/server-workers/) page
recommends `--workers` and never mentions Gunicorn, and Uvicorn's
[deployment docs](https://uvicorn.dev/deployment/) say "The `uvicorn.workers` module is
deprecated". Uvicorn 0.54 (installed) restarts workers that die (checked:
`uvicorn/supervisors/multiprocess.py`, `keep_subprocess_alive`).

## Done when
- [ ] `backend/Dockerfile`: `CMD` (exec form) runs Uvicorn **without** `--reload`. The number of
      workers comes from the environment, not a hard-coded flag.
- [ ] `compose.yaml` is the **shared base**: services, images/builds, env vars, health checks,
      `depends_on`, the Postgres volume. No code mounts, no `--reload`, no published Postgres or
      Redis ports.
- [ ] New `compose.override.yaml` holds the **laptop-only** parts: the backend code mounts, a
      `command:` with `--reload`, and the published ports (8000, 5432, 6379). Compose loads it
      automatically, so `make up`, `make logs`, `make migrate` work exactly as before.
- [ ] Checked by hand: the plain image (`docker run`, no Compose) shows **several** worker
      processes; `make up` still reloads on save; `docker compose -f compose.yaml config --no-interpolate` (base
      only, what the server will start from) shows no `--reload`, no code mounts, no 5432/6379.
- [ ] `make lint` and `make test` pass; CI green.

## Your steps
1. Dockerfile `CMD` → 2. a worker-count setting in the Dockerfile → 3. create
`compose.override.yaml` and move the laptop-only lines into it → 4. check by hand.

Why the split works (Docker's [merge docs](https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/)):
"By default, Compose reads two files, a `compose.yaml` and an optional `compose.override.yaml`
file." With `-f`, only the files you name are used, so on the server (task D5)
`docker compose -f compose.yaml -f compose.prod.yaml up` skips your laptop settings. When files
merge, `command` is replaced, but `ports` are **added together**, which is why ports live in the
override and not in the base.

**Think first:**
- Uvicorn reads the worker count from an environment variable if `--workers` isn't given
  (`uvicorn --help`: "Defaults to the $WEB_CONCURRENCY environment variable if available, or 1").
  Why is an env var better than `--workers 2` in the `CMD`, for an image that will run on
  different machine sizes?
- `--reload` and `--workers` can't be used together. Checked in `uvicorn/config.py`: with both,
  Uvicorn logs `"workers" flag is ignored when reloading is enabled.` If the image sets a worker
  count and Compose adds `--reload`, what will you see in `make logs`? Do you want to silence it?
- Which lines in today's `compose.yaml` would be wrong or risky on a server? (Hint: anything that
  needs your source code on disk, or opens the database to the internet.)
- How many workers for a t3.micro (2 vCPUs, 1 GiB; checked with `aws ec2 describe-instance-types`)? There's no right answer yet; Phase 2 measures it.
  Pick a small default and note it as a parameter.

## Check yourself
```
make lint && make test
docker build -t seatrush-backend:prod backend
docker run --rm -d --name sr-prod -e DATABASE_URL=postgresql+asyncpg://x:y@localhost/z \
  -e REDIS_URL=redis://localhost:6379/0 seatrush-backend:prod
docker top sr-prod          # one parent + N worker processes, no "reload"
docker logs sr-prod         # "Started parent process" ... "Started server process" xN
docker stop sr-prod
make up && make logs        # save a .py file → "Reloading..." still appears
docker compose -f compose.yaml config --no-interpolate   # base only: no --reload, no code mounts, no 5432/6379
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Two files, a few lines each. The image decides "how to run in production"; Compose decides
"how I like it on my laptop".
</details>
<details><summary>Level 2: concept + docs</summary>

- Exec form, so signals reach Uvicorn and it can shut down cleanly: FastAPI's
  [Docker page](https://fastapi.tiangolo.com/deployment/docker/) ("always use the exec form").
- `ENV NAME=value` in a Dockerfile sets a default that `docker run -e NAME=...` (or Compose
  `environment:`) can override.
- Compose: a service's `command:` replaces the image's `CMD`
  ([Compose file reference: `command`](https://docs.docker.com/reference/compose-file/container-spec/#command)).
</details>
<details><summary>Level 3: shape</summary>

```
Dockerfile (runtime stage)
  ENV WEB_CONCURRENCY=<small number>
  CMD ["uvicorn", "seatrush.main:app", "--host", "0.0.0.0", "--port", "8000"]

compose.yaml (base): keep services, build, environment, healthcheck, depends_on, volumes:
  postgres_data. Remove from it: backend `volumes:` code mounts, all `ports:`.

compose.override.yaml (new, laptop only)
  services:
    postgres:
      ports: ["5432:5432"]
    redis:
      ports: ["6379:6379"]
    backend:
      command: ["uvicorn", "seatrush.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
      ports: ["8000:8000"]
      volumes: (the three code mounts from today's compose.yaml)
      (optional) environment: WEB_CONCURRENCY=1   # quiets the "workers ignored" warning
```
</details>

## Out of scope (later)
- `--proxy-headers` / `--forwarded-allow-ips`: when a load balancer or proxy sits in front.
- Running migrations on deploy: part of the AWS deploy tasks.

## Notes
<!-- notes:start -->
Updated 12:31 (watch mode) — **done**
**Status:**
- ✅ `backend/Dockerfile`: exec-form `CMD` without `--reload`; `ENV WEB_CONCURRENCY=2` in the
  runtime stage. Plain image (`docker run`): `Started parent process [1]` + 2× `Started server
  process` = 2 workers.
- ✅ `compose.yaml` (shared base): services, env, health checks, `depends_on`. `docker compose -f
  compose.yaml config --no-interpolate` shows no `--reload`, no code mounts, no published ports.
- ✅ `compose.override.yaml` (laptop): `--reload`, `WEB_CONCURRENCY=1`, the three code mounts,
  ports 8000 / 5432 / 6379, and the `postgres_data` volume.
- ✅ `make up`: backend healthy; touching `seatrush/main.py` → `StatReload detected changes …
  Reloading...`; `/healthz` 200; same `seatrush_postgres_data` volume, so local data kept
  (`alembic current` → `1d81dc403193 (head)`).
- ✅ `make lint`, `make test` (43 passed)

**Decision (Rahil):** `postgres_data` lives in the override, not the base. ⚠️ Carry to task D5:
`compose.prod.yaml` **must** mount a named volume for Postgres, or every `down` + `up` on the
server starts with an empty database (Docker `compose down` docs: anonymous volumes "are not
automatically mounted by a subsequent `up`").
<!-- notes:end -->
