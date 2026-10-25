# ADR-0002: Repository structure

- **Status:** Accepted, 2026-10-25
- **Date:** 2026-10-07 (options updated 2026-10-22)
- **Phase:** 0

## Context
SeatRush will grow from two apps to roughly ten components (backend, frontend, worker,
payment simulator, load tests, observability config, Terraform, maybe a separate
waiting-room service). One person maintains all of it, with Claude. Rahil's earlier
projects (mostlyagent2, ai-org-messenger) used a flat top level with one folder per
service and by-type folders inside (`routes/`, `services/`, `models/`...).

## Options considered
### Option A — Monorepo, flat top level, by type inside (implemented 2026-10-22)
`backend/seatrush/{core,routers,schemas,services,repositories,models}/`,
`frontend/src/{pages,components,hooks,services,types,lib}/`, one folder per component
at the top level. Details: `docs/PROJECT_STRUCTURE.md`.
- Pros: familiar from Rahil's earlier projects; atomic cross-cutting changes; one CI;
  layer boundaries map directly onto import-linter's layers.
- Cons: one feature touches several folders (router, schema, service, repository,
  model). In mostlyagent2 the flat layer folders grew to 51 route files, 36 service
  files and a 1,097-line service; the ~400-line split rule exists to prevent that.

### Option B — Monorepo, grouped by role (`apps/`, `tools/`, `packages/`), domain-first inside
The original proposal: `apps/api/app/<domain>/{router,schemas,service,repository}.py`.
- Pros: code that changes together lives together; matches fastapi-best-practices,
  whose author says the by-type layout "didn't scale well for our monolith with many
  domains".
- Cons: unfamiliar; more nesting; needs cross-domain import rules.

### Option C — Polyrepo (one repo per component)
- Pros: hard isolation; independent versioning.
- Cons: cross-cutting changes need several PRs; versioning overhead for a solo
  developer; Claude can't see the whole system in one session.

## Decision
Option A: one repo, flat top level, folders by type inside each component.

## Reasoning
(Written by Claude from Rahil's choices in chat, 2026-10-22.)
- Same layout as Rahil's earlier projects (mostlyagent2, agent), so no time is spent learning a new one.
- Accepted downside: one feature touches several folders. The ~400-line split rule and
  import-linter keep that in check.
- Revisit if a signal in "How we'll know it was wrong" fires.

## Consequences
- Top-level folders: one per component, plus `infra/` and `docs/`. The layout can
  change; each move is recorded in the change log of `docs/PROJECT_STRUCTURE.md`.
- Phase 0 adds boundary enforcement: import-linter and ESLint `import/no-restricted-paths`.
- `paysim/` stays an independent project that never shares code with `backend/`.
- Shared code between components and uv workspaces only when a growth trigger fires.

## How we'll know it was wrong
- Files keep passing ~400 lines, or a layer folder keeps growing past ~25 files.
- Boundary-rule exceptions keep piling up.
- CI time grows past ~10 minutes because everything rebuilds on every change.
