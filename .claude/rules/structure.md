<!-- last-reviewed: 2026-11-30 -->
# Project structure rules (always loaded)
Full guide with reasons: `docs/PROJECT_STRUCTURE.md`. Decision: ADR-0002.

## Where things go
- Flat top level: one folder per component (`backend/`, `frontend/`, later `loadtest/`,
  `paysim/`), plus `infra/` and `docs/`. (ADR-0002)
- The layout will change as SeatRush grows. Move things when there's a reason, and
  record the reason in `docs/PROJECT_STRUCTURE.md` (an ADR only for big moves, like
  splitting a service). (ADR-0002)
- Don't create a folder before the phase that needs it (see the target layout).
- Every component folder has a registry row in `CLAUDE.md` and a rules file in
  `.claude/rules/components/`. Use the `new-component` skill.

## Boundaries
- Backend code is organized by type: `backend/seatrush/{routers,schemas,services,repositories,models}/`,
  one file per domain in each (`services/orders.py`). No `utils.py` or `helper/`
  dumping grounds. (ADR-0002)
- Backend imports only go down: routers → services → repositories → models.
  `seatrush/core/` imports nothing else from `seatrush/`. Enforced by import-linter in `make lint` and CI. (ADR-0002)
- Frontend code is organized by type: `frontend/src/{pages,components,hooks,services,types,lib}/`.
  Pages compose components and hooks; components never import pages. No barrel
  `index.ts` files. (ADR-0002)
- Split a file that passes ~400 lines into a subfolder (`services/orders/`). (ADR-0002)
- Product code (`backend/`, `frontend/`) never imports from `loadtest/` or `paysim/`.
  `paysim/` shares no code with anything.
- Shared code between components is earned: only when a 2nd component needs the same
  code and divergent copies would cause bugs. Propose it with an ADR first.
- Never hand-edit generated code; change the source and regenerate.

## Changes
- Moving or renaming folders, or any change spanning 2+ components: show a plan first
  and wait for a yes.
- Tests mirror the source tree (`backend/tests/services/`, colocated `*.test.tsx` in
  the frontend).
