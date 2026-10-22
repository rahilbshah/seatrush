---
paths:
  - "**/tests/**"
  - "**/test_*.py"
  - "**/*.test.ts"
  - "**/*.test.tsx"
---
<!-- last-reviewed: 2026-10-06 -->
# Testing conventions
- Python: pytest. Async API tests use `httpx2.AsyncClient` with `ASGITransport`; simple
  sync tests may use FastAPI's `TestClient`. (review 2026-10-22)
- Use a real Postgres test database, never SQLite. *Why: locking, constraints and
  isolation levels behave differently, and those are what we're testing.* (setup)
- Each test is isolated (transaction rollback or truncate); tests never depend on order. (setup)
- Name tests by behaviour: `test_second_booking_for_same_seat_is_rejected`. (setup)
- Concurrency tests fire real parallel requests (`asyncio.gather`), not mocked locks. (setup)
- Arrange / Act / Assert, with one behaviour per test. (setup)
- Frontend: Vitest + Testing Library; test what the user sees, not implementation details. (setup)
