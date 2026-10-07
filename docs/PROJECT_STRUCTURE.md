# SeatRush — Project Structure

How the repository is organized, why, and how it is allowed to grow. The decision is
recorded in `docs/adr/0002-repository-structure.md`; the short, enforceable version is in
`.claude/rules/structure.md`.

## Principles
1. **One repository (monorepo).** One person maintains everything, cross-cutting changes
   (API + web + infra) land in one commit, and Claude can see the whole system.
2. **Top-level folders are organized by role, and the list is fixed.** Adding a new
   top-level folder requires an ADR.
3. **Inside an app, organize by domain/feature, not by file type.** Code that changes
   together lives together (`booking/` holds its router, schemas, service and SQL).
4. **Dependencies flow in one direction, enforced by tools, not willpower.**
   `import-linter` for Python, ESLint `import/no-restricted-paths` for TypeScript.
5. **Shared code is earned.** Nothing goes in `packages/` until a second component
   genuinely needs it. Duplication is cheaper than the wrong abstraction.
6. **Product code and tooling are separate.** Things that exist to test or operate the
   product (`tools/`) are never imported by product code (`apps/`).
7. **Everything is code, in a predictable place.** Infra, dashboards, load tests and
   docs live in git next to the code they describe.
8. **Generated code is never hand-edited.** Change the source and regenerate.
9. **Structure changes have triggers, not dates.** Each growth step below names the
   evidence that justifies it.

## Target layout
The annotation shows when each folder appears. Don't create folders before their phase.

```
seatrush/
├── apps/                     product code we deploy
│   ├── api/                  FastAPI service ............................ Phase 0
│   └── web/                  React SPA .................................. Phase 0
├── tools/                    exists to test/operate the product; never deployed as product
│   ├── loadtest/             k6 scenarios ............................... Phase 1
│   └── paysim/               fake payment provider ...................... Phase 3
├── packages/                 shared libraries; stays empty until earned (see Growth)
├── infra/
│   ├── observability/        Prometheus/Grafana config + dashboards ..... Phase 2
│   └── terraform/
│       ├── modules/          reusable modules (network, ecs-service, rds) Phase 7
│       └── envs/
│           └── dev/          one root module + one state per environment  Phase 7
├── docs/                     product, roadmap, ADRs, postmortems, guides
├── .github/workflows/        CI/CD
├── .claude/                  Claude Code setup (rules, skills, hooks)
├── compose.yaml              local development stack
├── Makefile                  one entry point for every common command
├── .env.example              every variable the local stack needs, dummy values
├── CLAUDE.md
└── README.md
```

**Why `paysim` is in `tools/`, not `apps/`:** it stands in for an external company
(Razorpay, Stripe). A real provider shares no code with you and only talks over HTTP and
webhooks. So paysim gets its **own** uv project and lockfile, is never a workspace member,
and nothing in `apps/` may import it. If it ever shares code with the API, the simulation
stops being realistic.

## Inside `apps/api` (domain-first)
```
apps/api/
├── pyproject.toml · uv.lock · alembic.ini · Dockerfile
├── alembic/versions/
├── app/
│   ├── main.py               app factory: middleware, routers, exception handlers
│   ├── core/                 cross-cutting, imports no domain
│   │   ├── config.py · database.py · logging.py · errors.py · security.py · pagination.py
│   ├── auth/                 one folder per domain; include only the files it needs:
│   │   ├── router.py         HTTP in/out only
│   │   ├── schemas.py        Pydantic request/response models
│   │   ├── models.py         SQLAlchemy models
│   │   ├── service.py        business rules, owns transactions
│   │   ├── repository.py     all SQL for this domain
│   │   ├── dependencies.py · exceptions.py · constants.py
│   ├── venues/  events/  inventory/  orders/  payments/  tickets/
│   ├── queue/                waiting room ............................... Phase 6
│   └── agent/                AI support agent ........................... Phase 8
└── tests/                    mirrors app/: tests/auth/, tests/orders/, ...
```
- Based on the domain-first structure from `fastapi-best-practices` (inspired by
  Netflix's Dispatch). **One deliberate difference:** we keep a separate
  `repository.py` per domain so that all SQL, including the locking queries that are core
  learning in Phase 3, sits in one obvious place.
- **`inventory/` is its own domain** because it's the hot path (seat status, holds, GA
  counters) and the first candidate for special treatment at scale.
- **Cross-domain calls go through the other domain's `service`,** imported with an
  explicit name: `from app.inventory import service as inventory_service`. Never reach
  into another domain's `repository` or `models`.
- **Enforced with import-linter** (configured in Phase 0): `app.core` imports no domain;
  inside each domain, `router → service → repository` only, never upward.

## Inside `apps/web` (feature-first)
```
apps/web/src/
├── app/                      routes, providers, router: composes features
├── features/                 one folder per feature; include only what it needs:
│   ├── auth/  events/  seat-map/  checkout/  tickets/  organizer/
│   ├── queue/ ............................................................ Phase 6
│   └── support-agent/ .................................................... Phase 8
│       (each: api/ components/ hooks/ types/ utils/)
├── components/               shared UI only
├── config/ · hooks/ · lib/ · types/ · utils/ · testing/
```
- Based on `bulletproof-react`. Code flows **shared → features → app**, never backwards.
- **Features don't import from each other.** Compose them in `app/`. Enforced with
  ESLint `import/no-restricted-paths` (configured in Phase 0).
- **Import files directly, no barrel `index.ts` files.** bulletproof-react dropped them
  because they interfere with Vite's tree shaking.
- File names are kebab-case (`seat-grid.tsx`); component names are PascalCase.

## Inside `infra/terraform`
- `modules/` holds reusable building blocks; `envs/<env>/` holds one root module per
  environment, each with **its own state**. This follows HashiCorp's own guidance:
  shared modules, plus a separate folder (and separate state) per environment.
- Start with `envs/dev` only. Add `prod` when there's a reason to run two.
- **Later, by ADR:** if one environment's plan gets slow or its blast radius too large,
  split it into stacks by lifecycle (network → data → apps), linked through remote state.
  You did this at F(x) with `terraform_remote_state`.

## Growth: what changes, and the trigger that justifies it
| Step | Trigger (evidence, not a feeling) | What changes |
|---|---|---|
| Add a shared package | A 2nd component needs the same code, and divergent copies would cause bugs | Create `packages/<name>/`, make it a uv workspace member, record an ADR |
| Turn Python into a uv workspace | The first shared Python package appears | Root `pyproject.toml` with `[tool.uv.workspace]`. Never include `tools/paysim` |
| Background worker (Phase 5) | Async work exists | **Default:** a second entrypoint/container from `apps/api`, sharing its code. Split into `apps/worker` only if dependencies, deploy cadence or scaling clearly diverge |
| Split a domain into its own service | Load tests show it needs different scaling, or failure isolation is required | New `apps/<name>/`; the waiting room in Phase 6 is the most likely candidate. ADR required |
| Second Terraform environment | You need a stable env while experimenting | `envs/prod/` (or `staging/`) calling the same modules |
| Code-intelligence plugins for Claude | Claude spends many reads searching for symbols | Install the TypeScript and Python language-server plugins from the official marketplace |

**What we deliberately don't do:** polyrepo, microservices from day one, a `packages/`
folder full of "might be useful" code, a `utils/` dumping ground at the root, or
per-folder `CLAUDE.md` files (one person maintains everything, so central path-scoped
rules in `.claude/rules/` fit better).

## Naming
| Thing | Convention | Example |
|---|---|---|
| Top-level and TS folders/files | kebab-case | `seat-map/`, `seat-grid.tsx` |
| Python packages and modules | snake_case (must be importable) | `app/inventory/repository.py` |
| React components | PascalCase names | `SeatGrid` |
| Domains/features | singular nouns where natural | `inventory`, `checkout` |
| Branches | `type/short-description` | `feat/seat-holds` |
| Docker images | `seatrush-<component>` | `seatrush-api` |

## Where does a new file go?
- A new endpoint or business rule → the matching domain in `apps/api/app/<domain>/`
- Something every domain uses (DB session, error base class) → `apps/api/app/core/`
- A new page or UI flow → `apps/web/src/features/<feature>/`, wired up in `src/app/`
- A UI piece used by 2+ features → `apps/web/src/components/`
- A k6 scenario → `tools/loadtest/`
- A dashboard or alert rule → `infra/observability/`
- AWS resources → a module in `infra/terraform/modules/`, used from `envs/<env>/`
- A one-off dev script → `tools/scripts/` (create it when the first script appears)
- Unsure → ask, or run `/adr` if it might need a new top-level folder

## Sources (verified 2026-10-07)
- FastAPI domain-first structure: https://github.com/zhanymkanov/fastapi-best-practices
- React feature-first structure, import rules, barrel files: https://github.com/alan2207/bulletproof-react/blob/master/docs/project-structure.md
- uv workspaces, incl. when not to use them: https://docs.astral.sh/uv/concepts/workspaces
- Terraform environments in separate folders with separate state: https://hashicorp.com/blog/structuring-hashicorp-terraform-configuration-for-production
- Terraform module layout: https://developer.hashicorp.com/terraform/language/modules/develop/structure
- import-linter contracts: https://import-linter.readthedocs.io
- Claude Code in large codebases: https://code.claude.com/docs/en/large-codebases
