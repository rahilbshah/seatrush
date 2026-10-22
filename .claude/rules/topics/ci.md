---
paths:
  - ".github/**"
---
<!-- last-reviewed: 2026-10-06 -->
# CI conventions
- CI runs on every push and pull request: lint, type check, tests, build. (setup)
- Pin action versions; never use `@main` for third-party actions. (setup)
- Cache dependencies (uv, npm) keyed on lock files. (setup)
- Tests run against a Postgres service container, same major version as production. (setup)
- Secrets come from GitHub secrets; from Phase 7, AWS access uses OIDC, never stored keys. (setup)
- A failing check blocks merge. Never disable a check to get green. (setup)
