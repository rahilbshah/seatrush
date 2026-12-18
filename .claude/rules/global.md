<!-- last-reviewed: 2026-12-18 -->
# Global conventions (apply to every service)

Each rule says what to do, why, and where it came from. Delete a rule when its reason
stops being true.

## Data
- Money is stored and passed as **integer paise** (`amount_paise: int`). Never float or
  Decimal-as-string in APIs. *Why: floats lose paise (0.1 + 0.2 ≠ 0.3).* (setup)
- Timestamps are timezone-aware **UTC** in storage and APIs (ISO 8601 with `Z`); convert
  to IST only in the UI. *Why: servers and DBs in other regions.* (setup)
- Primary keys are **UUIDs** (`gen_random_uuid()`), one id per row, safe to show in APIs.
  *Why: sequential IDs leak volume and invite scraping.* Revisit with UUIDv7 if the
  Phase 1 seed shows slow inserts (Postgres 18 / Python 3.14 have it built in). (Rahil, 2026-11-30)
- Every table has `created_at` and `updated_at`. (setup; confirmed task 05)

## APIs
- JSON field names are `snake_case` in the API; the web app converts nothing by hand. (setup)
- Errors use one shape everywhere:
  `{"error": {"code": "SEAT_UNAVAILABLE", "message": "...", "request_id": "..."}}`.
  `code` is stable and machine-readable; `message` is for humans. (setup; confirmed commit ead40a1)
- Never return stack traces or SQL errors to clients. (setup)
- List endpoints are paginated from day one, with a maximum page size. (setup)
- From Phase 3: every retryable write accepts an `Idempotency-Key` header. (setup)

## Reliability
- Every network call (DB, Redis, HTTP, broker, LLM) has an explicit **timeout**.
  *Why: a missing timeout turns one slow dependency into a full outage.* (setup; confirmed tasks 03–04)
- Retries only on idempotent operations, with exponential backoff + jitter and a cap. (setup)
- Configuration comes from environment variables via one settings module per service.
  No hard-coded hosts, ports, limits or secrets. (setup; confirmed task 03)

## Logging and observability
- From Phase 2 (`core/logging.py`): logs are structured JSON. Every line carries `request_id`, plus `user_id` and
  `event_id` when known. *Why: you can't grep your way out of a drop.* (setup)
- Never log secrets, tokens, passwords, full card-like numbers, or full request bodies. (setup)
- Log at boundaries (request in/out, external calls, state changes), not every line. (setup)

## Security
- Validate all input at the edge (Pydantic / zod). Trust nothing from the client,
  including prices and seat status. (setup)
- Authorization is checked in the service layer on every request, not only in the UI. (setup)
- Real secrets live only in `.env` (or `.env.local` / `.env.<name>.local`), all
  gitignored, and in a secrets manager in AWS. Claude is denied reading those files.
  Never put real values in any other `.env.*` name. Keep `.env.example` current with
  dummy values (Claude may read it). (review 2026-10-07)
- Text written by users or organizers is **untrusted** everywhere, including in AI prompts. (setup)

## Testing
- Every bug gets a failing regression test **before** the fix. (setup)
- Booking and payment code must have tests for concurrent and retried requests. (setup)
- Tests never call real external services. (setup)

## Git
- Conventional Commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`. (setup)
- One logical change per commit. Run `make lint` and `make test` before committing. (setup)
- Never commit generated files, `.env`, or large seed data. Exception: lockfiles
  (`uv.lock`, and the frontend's lockfile) are always committed. *Why: without them every install
  can resolve different versions.* (review 2026-10-22)
