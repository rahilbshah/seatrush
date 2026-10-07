<!-- last-reviewed: 2026-10-07 -->
# Project structure rules (always loaded)
Full guide with reasons: `docs/PROJECT_STRUCTURE.md`. Decision: ADR-0002.

## Where things go
- Top-level folders are fixed: `apps/` (product we deploy), `tools/` (test/operate the
  product), `packages/` (shared libraries), `infra/`, `docs/`. Never create another
  top-level folder without an ADR. (ADR-0002)
- Don't create a folder before the phase that needs it (see the target layout).
- Every component in `apps/`, `tools/` or `packages/` has a registry row in `CLAUDE.md`
  and a rules file in `.claude/rules/components/`. Use the `new-component` skill.

## Boundaries
- API code is domain-first: `apps/api/app/<domain>/` holds that domain's router,
  schemas, models, service and repository. `app/core/` imports no domain. (ADR-0002)
- Cross-domain calls go through the other domain's `service` only, imported with an
  explicit name (`from app.inventory import service as inventory_service`).
- Web code is feature-first: shared → features → app. Features never import from each
  other; compose them in `src/app/`. No barrel `index.ts` files. (ADR-0002)
- Nothing in `apps/` imports from `tools/`. `tools/paysim` shares no code with anything.
- Shared code is earned: create a package only when a 2nd component needs the same code
  and divergent copies would cause bugs. Propose it with an ADR first.
- Never hand-edit generated code; change the source and regenerate.

## Changes
- Moving or renaming folders, or any change spanning 2+ components: show a plan first
  and wait for a yes.
- Tests mirror the source tree (`tests/<domain>/`, colocated `*.test.tsx` in web).
