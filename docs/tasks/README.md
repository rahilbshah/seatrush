# SeatRush task board

Open any task in VS Code and press `Cmd+Shift+V` to read it as a formatted page.
Task files move between folders as they progress: `todo/` → `in-progress/` → `done/`.
The phase checklist stays in `docs/ROADMAP.md`; these files are the detailed version.

## How to work a task
1. Move the file from `todo/` to `in-progress/` (only one at a time).
2. Type `/watch` in Claude Code. Claude watches your saves and updates the task's
   **Notes** section: what passes, what fails, and a one-line nudge.
3. Stuck? Open the hints in the task one level at a time, or type `/hint`.
4. All "Done when" boxes ✅ and checks pass → Claude moves the file to `done/` and commits
   it without asking (never pushes). Run `/review` before that if you want a review.

## Difficulty
★ warm-up (you know most of it) · ★★ needs a doc or two · ★★★ real design work.
Early tasks give you a skeleton with gaps; later ones give you only the goal.
Why this shape: removing structure one step at a time ("fading") helps people move from
examples to solving problems themselves
([Atkinson, Renkl & Merrill 2003](https://faculty.engineering.asu.edu/mre/wp-content/uploads/sites/31/2020/02/Exp_Rev_LI06.pdf));
experienced people need less structure, or it gets in the way
([expertise reversal](https://www.structural-learning.com/post/worked-examples)); and help
you open only when stuck gave the same learning in less time than no help
([Hou, Ericson & Wang 2023](https://par.nsf.gov/servlets/purl/10510493)).
These studies are on students, not senior engineers, so treat them as a guide.

## Order (decided by Rahil, 2026-12-22)
1. **Booking:** tasks 14 to 19
2. **Frontend:** tasks 11 and 12, then the event and booking pages
3. **AWS on Fargate:** D8

## Phase 0 board
| # | Task | ★ | Status |
|---|---|---|---|
| 00 | Decide ADR-0002 (structure): Option A, written by Claude | ★ | done |
| 01 | [Docker Compose: Postgres + Redis + backend, with health checks](done/01-compose.md) | ★ | done |
| 02 | [Makefile: up, down, logs, test, lint](done/02-makefile.md) | ★ | done |
| 03 | [Async SQLAlchemy engine + session; `/readyz` checks Postgres](done/03-database-readyz.md) | ★★ | done |
| 04 | [Redis client; `/readyz` checks Redis; the "Break it" experiment](done/04-redis-readyz.md) | ★★ | done |
| 05 | [Alembic + first migration (`users`)](done/05-alembic-users.md) | ★★ | done |
| 06 | [pytest against a real Postgres, isolated per test](done/06-pytest-postgres.md) | ★★ | done |
| 07 | [GitHub Actions CI (ruff, mypy, pytest with Postgres)](done/07-github-actions-ci.md) | ★★ | done |
| 08 | Import boundaries with import-linter (Claude wrote it at Rahil's request) | ★★ | done |
| 09 | Auth decision: Redis sessions ([ADR-0003](../adr/0003-auth-sessions-in-redis.md)) | ★★ | done |
| 10 | Register / login / logout / me, argon2 hashing: [10a hashing](done/10a-password-hashing.md) ✅ → [10b register](done/10b-register.md) ✅ → [10c login/logout](done/10c-login-logout.md) ✅ → [10d me](done/10d-me.md) ✅ | ★★★ | done |
| 11 | [Frontend scaffold; calls `/healthz` with TanStack Query](done/11-frontend-scaffold.md) | ★★ | done |
| 12 | [Frontend login/register pages + protected route](done/12-login-pages.md) | ★★★ | done |
| 13 | [Production server mode](done/13-production-server.md): `uvicorn --workers` in the image, `--reload` only in `compose.override.yaml` | ★★ | done |


## Phase 1 board: booking (started 2026-12-22, before tasks 11 and 12)
Small tasks, about one sitting each. Later ones get their file when you reach them.
| # | Task | ★ | Status |
|---|---|---|---|
| 14 | [Tables: `venues`, `sections`, `seats`](done/14-venue-tables.md) | ★★ | done |
| 15 | [API: create a venue with its seats](done/15-create-venue.md) | ★★ | done |
| 16a | [Event tables: `events`, `event_sections`, `event_seats`](done/16a-event-tables.md) | ★★ | done |
| 16b | [API: create an event with its prices and seats](done/16b-create-event.md) | ★★ | done |
| 17 | [Public API: list events, event page, seat map](done/17-public-events.md) | ★★ | done |
| 18a | [Order tables: `orders`, `tickets`](done/18a-order-tables.md) | ★★ | done |
| 18b | [Booking v0: `POST /orders`, naive on purpose](done/18b-booking-v0.md) | ★★★ | done |
| 19 | [Load test it and watch it oversell](done/19-contention-test.md) | ★★★ | done |

## DevOps slice: AWS test server (Phase 7 pulled forward, decided 2026-12-18)
| # | Task | ★ | Status |
|---|---|---|---|
| D1 | Budget alarm | ★ | done (existing console budget, checked 2026-12-19; brought under Terraform in D2) |
| D2 | [Terraform remote state in S3 + budget under Terraform](done/D2-terraform-state.md) | ★★★ | done (budget in `account/`, not `envs/dev`) |
| D3 | `infra/terraform/` layout grows with D2 (`bootstrap/`, `account/`, `envs/dev/`; `modules/` when needed) | ★ | done with D2 |
| D4 | [ECR repository + GitHub Actions OIDC role; CI builds and pushes the image](done/D4-ecr-oidc.md) | ★★★ | done |
| D5 | [EC2 test server (t3.small, own VPC, SSM only), `compose.prod.yaml`, Parameter Store; first deploy by hand](done/D5-ec2-test-server.md) | ★★★ | done |
| D6 | [Deploy from CI over SSM; `make` targets; deploy to a brand-new server](todo/D6-deploy-from-ci.md) | ★★★ | dropped 2026-12-22, replaced by D8 |
| D7 | Extras: Packer AMI with Docker baked in (start from your `devops/terraform/03-ami-bake/image.pkr.hcl`; Packer binary not installed on this Mac); CloudWatch logs + alarm | ★★ | |
| D8 | AWS on ECS Fargate: ALB, RDS, ElastiCache, deploy from CI, all in Terraform; created for a session and destroyed after. Needs an ADR first (AWS compute) | ★★★ | after booking and the frontend (decided 2026-12-22) |

Already done: `git init` · backend scaffold (uv, settings) · Dockerfile · `/healthz`.
Claude writes the next task file when you start the one before it, so each one can
build on what you actually wrote.
