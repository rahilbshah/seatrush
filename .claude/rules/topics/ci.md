---
paths:
  - ".github/**"
---
<!-- last-reviewed: 2026-12-18 -->
# CI conventions
- CI runs on pushes to `main` and on every pull request: tests, then lint (ruff, mypy,
  import-linter). A build step joins when the frontend exists. (setup; confirmed task 07)
- Pin action versions; never use `@main` for third-party actions. (setup; confirmed task 07)
- Cache dependencies (uv, npm) keyed on lock files. (setup; confirmed task 07)
- Tests start their own Postgres with testcontainers (same major version as production),
  so CI and local runs use the same setup. (task 06, task 07)
- Secrets come from GitHub secrets; from Phase 7, AWS access uses OIDC, never stored keys. (setup)
- A failing check blocks merge. Never disable a check to get green. (setup)
