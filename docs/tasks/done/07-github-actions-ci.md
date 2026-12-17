# 07 — GitHub Actions CI: lint, types, tests on every push   ★★

**Goal:** every push to `main` and every pull request runs `make lint` and `make test` on
GitHub, and a red check is visible before anything merges.
**Why it matters:** CI is the gate between "works on my laptop" and "safe to deploy". In
Phase 7 the same pipeline will build the Docker image and deploy to AWS. Interviewers for
DevOps roles often ask you to walk through a workflow file line by line.
**Roadmap:** "GitHub Actions CI: ruff, mypy, pytest (with a Postgres service), web lint +
typecheck + build". The web part comes with the frontend (task 11). Our tests start their
own Postgres with testcontainers, so CI doesn't need a separate Postgres service.
**Phase 0 exit criteria:** "you can explain every line of ... the CI workflow without looking".
**New dependencies:** none (actions run on GitHub's machines).

## Done when
- [ ] `.github/workflows/ci.yml` runs on push to `main` and on pull requests.
- [ ] One job on `ubuntu-24.04`: checkout → install uv → install deps from the lockfile →
      lint → test.
- [ ] Actions pinned to exact versions (our rule: `.claude/rules/topics/ci.md`), never `@main`.
- [ ] uv's cache is on, so the second run is faster than the first.
- [ ] The run is **green** on GitHub for your push.
- [ ] Proof that red works: a pull request with a deliberate lint error shows a **failing**
      check. Then close it without merging.
- [ ] You can explain each line to Claude in your own words.

## Your steps
1. Create `.github/workflows/ci.yml` at the repo root.
2. Write the workflow (shape below).
3. `git add`, commit, and push (`git push`; SSH is set up).
4. Watch it on GitHub: the **Actions** tab of your repo.
5. Make a branch, break lint on purpose, push it, open a pull request, see it go red.

**Think first:** CI could run `uv run ruff check .` and friends directly, or just
`make lint` and `make test`. Which one means you can never have "passes locally, fails in
CI" because the two ran different commands?

## Check yourself
```
git push                      # then open https://github.com/rahilbshah/seatrush/actions
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

A workflow is three things: **when** it runs (`on:`), **where** it runs (`runs-on:`), and
**what** it runs (`steps:`). Your Makefile already knows the "what".
</details>
<details><summary>Level 2: concept + docs</summary>

- Workflow file syntax (`on`, `jobs`, `runs-on`, `steps`, `uses`, `run`):
  [GitHub workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
- uv in GitHub Actions (`astral-sh/setup-uv`, `enable-cache`, `uv sync --locked`):
  [uv GitHub Actions guide](https://docs.astral.sh/uv/guides/integration/github/)
- Latest versions on 2026-12-11 (checked on GitHub): `actions/checkout` **v7.0.1**,
  `astral-sh/setup-uv` **v10.4.2**.
- GitHub's `ubuntu-24.04` machines have Docker installed (checked in the runner-images
  list: Docker Client 28.0.4), so testcontainers works there.
- Your project pins Python in `backend/.python-version` (3.13).
</details>
<details><summary>Level 3: shape</summary>

```
name: CI
on:     push to main, and pull requests
jobs:
  backend:
    runs-on: ubuntu-24.04
    steps:
      - check out the code                         (actions/checkout, exact version)
      - install uv, cache on, Python from backend/.python-version   (astral-sh/setup-uv)
      - install dependencies exactly from uv.lock  (in backend/)
      - make lint
      - make test
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  backend:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7.0.1
      - uses: astral-sh/setup-uv@v10.4.2
        with:
          enable-cache: true
          working-directory: backend
      # TODO(Rahil): install the locked dependencies, then run lint and tests
```
(Checked in setup-uv v10.4.2's `action.yml`: `working-directory` is "the directory to
execute all commands in and look for files such as pyproject.toml".)
</details>

## Notes
<!-- notes:start -->
Updated 2026-12-17 (watch mode)
**Status:**
- ✅ `.github/workflows/ci.yml` runs on push to `main` and on pull requests
- ✅ one job on `ubuntu-24.04`: checkout → setup-uv → `uv sync --locked` → test → lint
- ✅ actions pinned to exact versions · ✅ uv cache on
- ✅ green: run 50061749938 on `main` (all steps success)
- ✅ red: PR #1 failed at "Run lint" (run 50062248057); closed unmerged, branch deleted
- ✅ explained back: `on:` ✅, working directories ✅; `--locked` and pinning taught
  (see chat 2026-12-17)

All done. Committed by Claude.
<!-- notes:end -->
