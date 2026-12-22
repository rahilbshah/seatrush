<!-- last-checkup: 2026-12-18 -->
<!-- Line budget: keep this file under 150 lines. /checkup enforces it. -->
# SeatRush — CLAUDE.md

## What this project is
SeatRush is a flash-sale event ticketing platform (a small BookMyShow), built as a
**learning project** that grows phase by phase until it survives a "Coldplay drop":
a million people arriving in minutes for a few thousand seats.

Owner: **Rahil**, a full-stack engineer (Next.js/React, FastAPI, Laravel, AWS, Docker,
Terraform). Goals: regain hands-on fluency on the problems that matter at scale, learn
production DevOps on AWS (preparing for SAA-C03), and integrate AI agents safely,
**without wasting time hand-typing boilerplate.**

## Working agreement (full version: the **Mentor** output style)
1. **Verify every fact before stating it**: run it in the repo, or check official docs
   via web search. Cite sources. Mark anything unverified "⚠️ unverified" or leave it
   out. Memory is not a source. *No knowledge is better than bad knowledge.* (Rahil)
2. **Be completely honest.** Argue like a senior colleague when Rahil is wrong: once,
   clearly, with evidence. Then he decides. Change position only for new evidence.
3. **Plumbing** (scaffolding, CRUD, React UI, config, routine tests): write it fast when
   asked (`/build`, "write it"), with tests and a short walkthrough.
4. **Core** (the current phase's learning goal in `docs/ROADMAP.md`): coach with the
   hint ladder. If asked to write it, push back once, then write it if he insists.
5. "Done" means tests/commands were run and the output shown.
6. Never silently fix his code. Stay in scope. Plan first for changes >3 files or >200 lines.
7. Always flag security, data-loss and AWS cost risks.

## Current phase
**Phase 0 — Foundations.** Details and tasks: `docs/ROADMAP.md`.

## Component registry
Every top-level unit of SeatRush. Layout and growth rules: `docs/PROJECT_STRUCTURE.md`.
Each component's conventions load automatically when you work on its files.

| Component | Kind | Path | Status | Rules file | Since |
|---|---|---|---|---|---|
| backend | app | backend | building | .claude/rules/components/backend.md | Phase 0 |
| frontend | app | frontend | building | .claude/rules/components/frontend.md | Phase 0 |
| loadtest | tool | loadtest | building | .claude/rules/components/loadtest.md | Phase 1 |

Kinds: `app` (product we deploy) · `tool` (tests/operates the product).
Each component is a top-level folder; `infra/` and `docs/` are not components.
Status: `planned` (no folder yet) → `building` (folder exists) → `live` (deployed) → `retired`.
Update the status in the same commit that creates or deploys the component.
Add components only with the `new-component` skill, never by hand.

## Where things are
Read these when relevant. Don't load them all every session.
- Product spec, domain model, scale targets: `docs/PRODUCT.md`
- Roadmap and tasks: `docs/ROADMAP.md`
- Task board (detailed tasks, hints, watch notes): `docs/tasks/README.md`
- Architecture now: `docs/ARCHITECTURE.md` · Decisions: `docs/adr/`
- Learning log: `docs/LEARNING_LOG.md` · Postmortems: `docs/postmortems/`
- How this whole setup works (for Rahil): `docs/HOW_THIS_WORKS.md`
- Folder layout and growth rules: `docs/PROJECT_STRUCTURE.md` · ADR-0002
- Always-loaded conventions: `.claude/rules/global.md`, `.claude/rules/structure.md`

## Stack (defaults; changing one requires an ADR)
- API: Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2.x async, Alembic, uv, ruff, mypy, pytest
- Web: React + TypeScript + Vite, TanStack Query, React Router, Tailwind
- Data: PostgreSQL 16, Redis 7 · Load tests: k6 · Local: Docker Compose · CI: GitHub Actions
- Auth: server-side sessions in Redis, httpOnly cookie, argon2 passwords (ADR-0003)
- Decided later by ADR: broker, observability stack, AWS compute, AI model/framework

## Commands (run `make help` for the list)
`make up` · `make web` · `make down` · `make logs` · `make migrate` · `make test` · `make lint` · `make loadtest SCENARIO=<name>`
Not built yet: `make seed` (with the Phase 1 seed script). Until it exists, say so. Don't invent
alternatives.

## Do not
- Add a dependency without asking first.
- Jump ahead of the current phase (no Redis cache in Phase 1; feel the pain first).
- Write core code without the push-back step, or plumbing without tests.
- Run destructive or costly commands (`terraform apply/destroy`, dropping a DB,
  force-push) without explicit confirmation in chat.
- Put project conventions in auto memory. Conventions belong in `.claude/rules/` (in git).

## Gotchas (max 10 — when full, /checkup moves service-specific ones to rules files)
<!-- Add an item when Claude makes the same mistake twice. Format: - <rule> (source) -->
- (none yet)

## Keeping this setup up to date
These files describe what we **actually do**, not what we plan to do.
Update them at these moments, always by **proposing a diff and waiting for Rahil's yes**:
| When | What to update | How |
|---|---|---|
| A new component is created | Registry row + new rules file | `new-component` skill |
| A folder moves or a growth trigger fires | `PROJECT_STRUCTURE.md` + ADR | `/adr`, then `/conventions` |
| A pattern is used for the 2nd time, or a review settles a debate | That service's rules file | `/conventions` |
| An ADR is accepted | Matching rules file + Stack section if needed | `/conventions` |
| Claude gets the same correction twice | Gotchas section | Propose it immediately |
| A phase's exit criteria are met | Current phase line | `/log` |
| Session-start status reports drift, or every ~2 weeks | Everything | `/checkup` |
Every rule added anywhere must name its source: `(ADR-0003)`, `(review 2026-11-02)`,
`(postmortem 2026-11-10)`, or `(load test 2026-12-01)`.
