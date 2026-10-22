---
name: new-component
description: Register a new SeatRush component (app or tool) and create its conventions file. Use this whenever Rahil starts a new service, app, worker, tool or simulator (for example "let's build the payment simulator", "add a worker", "set up load tests"), or whenever a new top-level folder (other than infra/ or docs/) appears without a registry row or rules file, even if he doesn't say "new component".
---
# New component

A component is a top-level folder: an `app` (product we deploy, like `backend/`) or a
`tool` (tests or operates the product, like `loadtest/`, `paysim/`). `infra/` and
`docs/` are not components. A file or folder inside an existing component is **not** a
new component.

## Steps
1. **Confirm it's a component and its kind**, following `docs/PROJECT_STRUCTURE.md`.
   Shared code between components needs a growth trigger and an ADR. Splitting a
   service out needs an ADR. If it's not a component, stop.
2. **Check the phase.** If the roadmap puts it in a later phase, say so and ask whether
   to continue anyway.
3. **Interview briefly** (one message, up to 4 questions): its one-line purpose, its
   language/framework, who calls it and what it calls, and whether an ADR is needed
   for a technology choice. If an ADR is needed, run the `adr` flow first.
4. **Draft the rules file** at `.claude/rules/components/<name>.md` from `template.md`
   in this skill folder:
   - `paths:` must match only this service's folder.
   - Start with at most 6 rules: ones that follow from `global.md`, the ADR, and the
     answers above. Mark each with its source. Don't invent rules for code that
     doesn't exist yet.
   - Leave Parameters values as `TBD` unless already decided.
5. **Draft the registry row** for `CLAUDE.md` (kind `app` or `tool`; status `planned` or `building`).
6. **Draft an ARCHITECTURE.md update**: one line in the current-state section, plus a
   diagram change if it's simple.
7. **Show all drafts together as diffs and wait for Rahil's yes.** Then write them.
8. **Scaffolding is plumbing**: offer `/build` for it. Follow the layout in
   `docs/PROJECT_STRUCTURE.md` for that kind of component.
