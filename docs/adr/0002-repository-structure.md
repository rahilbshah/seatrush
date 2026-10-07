# ADR-0002: Repository structure

- **Status:** Proposed (Rahil: accept, change, or reject. Then set the status and date.)
- **Date:** 2026-10-07
- **Phase:** 0

## Context
SeatRush will grow from two apps to roughly ten components (API, web, worker, payment
simulator, load tests, observability config, Terraform, maybe a separate waiting-room
service). One person maintains all of it, with Claude. Structure mistakes are cheap now
and expensive after Phase 3.

## Options considered
### Option A — Monorepo, organized by role, domain-first inside apps (proposed)
- Pros: atomic cross-cutting changes; Claude sees the whole system; one CI; clear
  growth rules; matches the domain/feature-first layouts recommended for FastAPI
  (fastapi-best-practices) and React (bulletproof-react).
- Cons: CI must be path-aware as it grows; needs enforced boundaries, or it becomes a
  big ball of mud.

### Option B — Monorepo, organized by file type inside apps (routers/, models/, services/)
- Pros: familiar from tutorials; fine for small apps.
- Cons: a change to "booking" touches five folders; doesn't scale with many domains
  (the reason fastapi-best-practices moved away from it).

### Option C — Polyrepo (one repo per component)
- Pros: hard isolation; independent versioning.
- Cons: cross-cutting changes need several PRs; versioning overhead for a solo
  developer; Claude can't see the whole system in one session.

## Decision
Option A, as described in `docs/PROJECT_STRUCTURE.md`.

## Reasoning (in my own words)
<!-- Rahil writes this when accepting. -->

## Consequences
- Fixed top-level folders: `apps/`, `tools/`, `packages/`, `infra/`, `docs/`. A new
  one requires an ADR.
- Phase 0 adds boundary enforcement: import-linter and ESLint `import/no-restricted-paths`.
- `tools/paysim` stays an independent project that never shares code with `apps/`.
- `packages/` and uv workspaces are introduced only when a growth trigger fires.

## How we'll know it was wrong
- Boundary-rule exceptions keep piling up (the domains are drawn wrong).
- Most features need edits in 4+ domains (the domain split is wrong).
- CI time grows past ~10 minutes because everything rebuilds on every change.
