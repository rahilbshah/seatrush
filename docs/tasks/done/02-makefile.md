# 02 — Makefile: up, down, logs, test, lint   ★

**Goal:** one short command for everything you do daily.
**Why it matters:** CI, README and you all run the same commands, so "works on my machine"
stops at the Makefile. `CLAUDE.md` already promises `make up / down / test / lint`.
**Roadmap:** "Makefile: up, down, test, lint, migrate, seed" (`migrate` and `seed` come
with task 05 and Phase 1).
**New dependencies:** none (GNU Make 3.81 ships with macOS; checked on your machine).

## Done when
- [ ] `make up` starts the stack (task 01) in the background; `make down` stops it.
- [ ] `make logs` follows the backend logs.
- [ ] `make test` runs the backend tests.
- [ ] `make lint` runs ruff (lint + format check) and mypy, and **fails** if any of them fails.
- [ ] `make` with no target prints the list of targets.
- [ ] All targets are declared phony.

## Your steps
1. Create `Makefile` at the repo root.
2. One target per command above. Backend commands run inside `backend/`.
3. Prove `make lint` fails: add an unused import to `backend/seatrush/main.py`, run
   `make lint; echo "exit=$?"`, see a non-zero exit, then remove the import.

## Check yourself
```
make            # prints targets
make lint; echo "exit=$?"
make test
make up && docker compose ps && make down
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

If you see `missing separator`, look at what character starts your recipe lines.
</details>
<details><summary>Level 2: concept + docs</summary>

- Recipe lines must start with a **tab**; each line runs in its own shell, so `cd` doesn't
  carry over to the next line.
- `.PHONY` tells make a target isn't a file.
- The first target in the file is the default.
- [GNU Make manual](https://www.gnu.org/software/make/manual/make.html): "Phony Targets",
  "Recipe Syntax".
</details>
<details><summary>Level 3: shape</summary>

```
.PHONY: <all target names>

help:   print each target and what it does
up:     compose up, detached, rebuild images
down:   compose down
logs:   compose logs, follow, backend only
test:   in backend/: uv run pytest
lint:   in backend/: ruff check, ruff format --check, mypy (stop at first failure)
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```make
.PHONY: help up down logs test lint

help:
	@echo "make up | down | logs | test | lint"

test:
	cd backend && uv run pytest

# TODO(Rahil): up, down, logs, lint
```
</details>

## Notes
<!-- notes:start -->
Updated 13:04 (watch mode)
**Status:**
- ✅ `make up` / `make down` (`docker compose`)
- ✅ `make logs` follows the backend logs
- ✅ `make test` → 9 passed
- ✅ `make lint` → ruff, `ruff format --check`, mypy all pass; proven to fail on bad code
- ✅ `make` alone prints the list of targets
- ✅ All targets phony

All done. Committed by Claude.
<!-- notes:end -->
