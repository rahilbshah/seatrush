---
paths:
  - "loadtest/**"
---
<!-- last-reviewed: 2026-12-22 -->
# Component: loadtest (tool)

**Purpose:** k6 scenarios that test the backend under load.
**Stack:** k6 2.x (installed with Homebrew), JavaScript.
**Talks to:** `make loadtest` → this → the backend's HTTP API only.

## Structure
```
loadtest/
  <scenario>.js    one file per scenario, run with make loadtest SCENARIO=<scenario>
  lib/             shared helpers (test users, events)
  oversold.sql     counts the tickets per seat after a run
```

## Rules
- One file per scenario, shared helpers in `lib/`. (task 19)
- Make test data through the public API; never import product code. (ADR-0002, task 19)
- Only run against local or our own test server, never someone else's. (task 19)
- Count expected refusals (`409`) apart from real errors. (task 19)

## Parameters
| Parameter | Value | Why / proven by |
|---|---|---|
| `contention.js` buyers / seats | 200 / 10 | Roadmap Phase 1; enough to oversell in every run (2026-12-22) |

## Gotchas we've hit
- Log in each user with their own cookie jar: a login ends the session whose cookie it carries. (task 19)
