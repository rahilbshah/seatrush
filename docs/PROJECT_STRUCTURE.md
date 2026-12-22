# SeatRush — Project Structure

How the repository is organized, why, and how it is allowed to grow. The decision is
recorded in `docs/adr/0002-repository-structure.md`; the short, enforceable version is in
`.claude/rules/structure.md`.

## Principles
1. **One repository (monorepo).** One person maintains everything, cross-cutting changes
   (backend + frontend + infra) land in one commit, and Claude can see the whole system.
2. **Flat top level: one folder per component.** The layout will change as we grow.
   Every move records its reason in the change log at the bottom of this file (an ADR
   for big moves, like splitting a service).
3. **Inside a component, organize by type** (routers, services, repositories... /
   pages, components, hooks...), with **one file per domain in each type folder**.
   Familiar from earlier projects; the rules below keep it from turning into one
   1,000-line file per layer.
4. **Dependencies flow in one direction, enforced by tools, not willpower.**
   `import-linter` for Python, ESLint `import-x/no-restricted-paths` for TypeScript.
5. **Shared code is earned.** Nothing is shared between components until a second one
   genuinely needs it. Duplication is cheaper than the wrong abstraction.
6. **Product code and tooling are separate.** `loadtest/` and `paysim/` exist to test
   the product; `backend/` and `frontend/` never import them.
7. **Everything is code, in a predictable place.** Infra, dashboards, load tests and
   docs live in git next to the code they describe.
8. **Generated code is never hand-edited.** Change the source and regenerate.
9. **Structure changes have triggers, not dates.** Each growth step below names the
   evidence that justifies it.

## Target layout
The annotation shows when each folder appears. Don't create folders before their phase.

```
seatrush/
├── backend/                  FastAPI service ............................ Phase 0
├── frontend/                 React SPA .................................. Phase 0
├── loadtest/                 k6 scenarios ............................... Phase 1
├── paysim/                   fake payment provider ...................... Phase 3
├── infra/
│   ├── observability/        Prometheus/Grafana config + dashboards ..... Phase 2
│   └── terraform/
│       ├── bootstrap/        state bucket, local state .................. D2
│       ├── account/          account-wide resources (budget) ............ D2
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

**Why `paysim` is separate from `backend`:** it stands in for an external company
(Razorpay, Stripe). A real provider shares no code with you and only talks over HTTP and
webhooks. So paysim gets its **own** uv project and lockfile, and nothing in `backend/`
may import it. If it ever shares code with the backend, the simulation stops being
realistic.

## Inside `backend` (by type)
```
backend/
├── pyproject.toml · uv.lock · alembic.ini · Dockerfile
├── alembic/versions/
├── seatrush/                 the Python package; every import starts with `seatrush.`
│   ├── main.py               the FastAPI app: middleware, routers, exception handlers
│   ├── core/                 config.py · database.py · logging.py · errors.py · security.py · pagination.py
│   ├── routers/              auth.py · events.py · orders.py ...   HTTP in/out only
│   ├── schemas/              auth.py · events.py · orders.py ...   Pydantic request/response models
│   ├── services/             auth.py · events.py · orders.py ...   business rules, own transactions
│   ├── repositories/         events.py · inventory.py · orders.py ...  all SQL
│   └── models/               user.py · event.py · seat.py ...      SQLAlchemy models
└── tests/                    mirrors seatrush/: tests/services/, tests/routers/, ...
```
- **One file per domain in each folder.** Domains: auth, venues, events, inventory,
  orders, payments, tickets (queue in Phase 6, agent in Phase 8). No `utils.py` or
  `helper/` dumping grounds.
- **Imports only go down:** routers → services → repositories → models. `core/` imports
  nothing else from `seatrush/`. Enforced with import-linter (configured in Phase 0).
- **`repositories/` holds all SQL**, so the locking queries that are core learning in
  Phase 3 sit in one obvious place.
- **A file past ~400 lines becomes a subfolder** (`services/orders.py` →
  `services/orders/`). The number is a judgment call, not a source: a flat layer folder
  in an earlier project grew a 1,097-line service file.

## Inside `frontend` (by type)
```
frontend/src/
├── main.tsx · router.tsx     entry point, providers, routes
├── pages/                    one folder per area: events/ checkout/ tickets/ organizer/ auth/
├── components/               reusable UI: seat-map/ ui/ layout/ ...
├── hooks/                    TanStack Query hooks and other hooks: use-events.ts ...
├── services/                 API calls: api-client.ts · events.ts · orders.ts ...
├── types/ · lib/ · testing/
```
- **Imports only go down:** pages → components/hooks → services → types/lib. Components
  never import pages. Enforced with ESLint `import-x/no-restricted-paths`.
- **Import files directly, no barrel `index.ts` files.** bulletproof-react dropped them
  because they interfere with Vite's tree shaking.
- File names are kebab-case (`seat-grid.tsx`); component names are PascalCase.

## Inside `infra/terraform`
- `modules/` holds reusable building blocks; `envs/<env>/` holds one root module per
  environment, each with **its own state**. This follows HashiCorp's own guidance:
  shared modules, plus a separate folder (and separate state) per environment.
- Start with `envs/dev` only. Add `prod` when there's a reason to run two.
- `bootstrap/` creates the S3 state bucket and keeps its own state locally (the bucket
  can't store the state of the config that creates it). `account/` holds account-wide
  resources that must outlive every environment, like the budget: an `envs/dev`
  `terraform destroy` must never delete them. (task D2, 2026-12-19)
- **Later, by ADR:** if one environment's plan gets slow or its blast radius too large,
  split it into stacks by lifecycle (network → data → apps), linked through remote state.
  You did this at F(x) with `terraform_remote_state`.

## Growth: what changes, and the trigger that justifies it
| Step | Trigger (evidence, not a feeling) | What changes |
|---|---|---|
| Share code between components | A 2nd component needs the same code, and divergent copies would cause bugs | ADR first; then a shared folder and a uv workspace. Never include `paysim` |
| Background worker (Phase 5) | Async work exists | **Default:** a second entrypoint/container from `backend`, sharing its code. Split into its own `worker/` folder only if dependencies, deploy cadence or scaling clearly diverge |
| Split a domain into its own service | Load tests show it needs different scaling, or failure isolation is required | New top-level folder; the waiting room in Phase 6 is the most likely candidate. ADR required |
| Layer folder gets crowded | A file passes ~400 lines, or a folder passes ~25 files | Subfolder per domain inside that layer |
| Second Terraform environment | You need a stable env while experimenting | `envs/prod/` (or `staging/`) calling the same modules |
| Code-intelligence plugins for Claude | Claude spends many reads searching for symbols | Install the TypeScript and Python language-server plugins from the official marketplace |

**What we deliberately don't do:** polyrepo, microservices from day one, shared code
"that might be useful", a `utils/` dumping ground, stray scripts at the root, or
per-folder `CLAUDE.md` files (one person maintains everything, so central path-scoped
rules in `.claude/rules/` fit better).

## Naming
| Thing | Convention | Example |
|---|---|---|
| Top-level and TS folders/files | kebab-case | `seat-map/`, `seat-grid.tsx` |
| Python packages and modules | snake_case (must be importable) | `seatrush/repositories/orders.py` |
| React components | PascalCase names | `SeatGrid` |
| Domain file names | plural for routers/services/repositories, singular for models | `services/orders.py`, `models/order.py` |
| Branches | `type/short-description` | `feat/seat-holds` |
| Docker images | `seatrush-<component>` | `seatrush-backend` |

## Where does a new file go?
- A new endpoint → `backend/seatrush/routers/<domain>.py`, its logic in `services/<domain>.py`,
  its SQL in `repositories/<domain>.py`
- Something every layer uses (DB session, error base class) → `backend/seatrush/core/`
- A new page → `frontend/src/pages/<area>/`, registered in `src/router.tsx`
- A UI piece used by 2+ pages → `frontend/src/components/`
- A k6 scenario → `loadtest/`
- A dashboard or alert rule → `infra/observability/`
- AWS resources → a module in `infra/terraform/modules/`, used from `envs/<env>/`
- A one-off dev script → `<component>/scripts/` (never at the root)
- Unsure → ask

## Change log
Every structure change, newest first, with its reason.
- 2026-10-22: `backend/app/` → `backend/seatrush/`. Reason: a project-named package,
  like `mostlyagent/api` and `agent/api` in Rahil's earlier projects. Kept a package
  (not flat modules) so `core`, `models`, `services` never clash with installed packages.
- 2026-10-22: `apps/api` → `backend/`, `apps/web` → `frontend/`, `tools/*` → top level;
  domain-first → by type in both. Reason: Rahil's choice (familiar from his earlier
  projects); see ADR-0002.

## Sources (verified 2026-10-07)
- FastAPI layout discussion (by type vs by domain): https://github.com/zhanymkanov/fastapi-best-practices
- React import rules, barrel files: https://github.com/alan2207/bulletproof-react/blob/master/docs/project-structure.md
- uv workspaces, incl. when not to use them: https://docs.astral.sh/uv/concepts/workspaces
- Terraform environments in separate folders with separate state: https://hashicorp.com/blog/structuring-hashicorp-terraform-configuration-for-production
- Terraform module layout: https://developer.hashicorp.com/terraform/language/modules/develop/structure
- import-linter contracts: https://import-linter.readthedocs.io
- Claude Code in large codebases: https://code.claude.com/docs/en/large-codebases
