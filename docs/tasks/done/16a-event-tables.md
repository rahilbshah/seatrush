# 16a — Event tables: `events`, `event_sections`, `event_seats`   ★★

**Goal:** three tables, one migration: a show at a venue, its price per section, and one row per
seat for that show.
**Why it matters:** `event_seats` is the table everyone competes for when a sale opens. Its unique
rule is the last protection against listing a seat twice.
**Roadmap:** Phase 1, "Models + migrations", the event part.
**New dependencies:** none.

## Decisions (2026-12-22)
- **Rahil writes** the three models, the migration and (in 16b) the query that fills
  `event_seats`. **Claude writes** the rest of 16b and all tests.
- **Deleting a venue that has events is refused** by the database (Rahil).
- **Event + seat are unique together** in `event_seats` (Rahil).
- **Prices in paise**, as integers (`global.md`).

## Done when
- [x] `Event`, `EventSection` and `EventSeat` models, one file each. UUID and timestamps as usual.
- [x] `events`: title, its venue, `starts_at`, `sales_open_at` (both with time zone).
- [x] `event_sections`: its event, its section, `price_paise`.
- [x] `event_seats`: its event, its seat, `status`, which starts as `available`.
- [x] The **database** refuses:
      - deleting a venue that has events
      - the same section twice in one event, or the same seat twice in one event
      - a negative price
      - a status other than `available`, `held` or `sold`
      - sales that open after the show starts
- [x] Deleting an event deletes its `event_sections` and `event_seats`.
- [x] One migration; `upgrade` → `downgrade` → `upgrade` works.
- [x] `make lint` and `make test` pass. (Claude writes the tests.)

## Your steps
1. `models/event.py`, then `models/event_section.py`, then `models/event_seat.py`.
2. Import them in `alembic/env.py`.
3. Generate the migration, format it, read it, `make migrate`.

**Think first:**
- Which foreign keys get `CASCADE` here, and which must not? You decided one of them already.
- Which column comes first in each unique rule? Think of the seat map page: "all seats of this
  event".

## Gotchas (tested 2026-12-22 on a throwaway Postgres 16)
- **No `CASCADE` means "refuse".** Without `ondelete`, deleting a venue with an event failed with
  `violates foreign key constraint`. That's what you want.
- **`status` has two options.** Text plus a check rule, or a Postgres enum type. With the enum,
  Alembic's generated `downgrade()` did **not** remove the type, so you'd add that by hand. I'd
  use text plus a check rule.
- **Alembic did write check rules** into the migration for new tables. Still look for them when
  you read it.

## Check yourself
```
docker compose exec backend alembic revision --autogenerate -m "create event tables"
cd backend && uv run ruff check --fix alembic; uv run ruff format alembic; cd ..
make migrate
make lint && make test
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

`Section` is your pattern for all three. New are the check rules and a default value for `status`.
</details>
<details><summary>Level 2: concept + docs</summary>

- `CheckConstraint` goes in `__table_args__`, next to `UniqueConstraint`. It takes the rule as SQL
  text and a name ([constraints](https://docs.sqlalchemy.org/en/21/core/constraints.html)).
- `server_default` gives a column its value in the database, like `created_at` does.
</details>
<details><summary>Level 3: shape</summary>

```
Event         venue_id → venues (refuse)      title, starts_at, sales_open_at
              check: sales open before the start
EventSection  event_id → events (cascade)     section_id → sections (?)   price_paise
              unique: event + section         check: price not negative
EventSeat     event_id → events (cascade)     seat_id → seats (?)         status
              unique: event + seat            check: one of three values
```
</details>

## Out of scope
- `POST /events` (16b). General admission tickets, holds, orders. Changing or cancelling events.

## Notes
<!-- notes:start -->
Closed 2026-12-22 15:11
- ✅ `Event` is done: right columns, a venue with events can't be deleted, and sales must
  open before the show starts (`<`, so not at the same moment either). ruff and mypy pass
- ✅ `EventSection` is done: one price per section per event, never negative (free is allowed).
  Deleting an event deletes its prices; deleting a section that has a price is refused
- ✅ `EventSeat` is done: a seat is listed once per event, starts as `available`, and can only be
  `available`, `held` or `sold`. Deleting the event removes it; deleting its seat is refused
- ✅ Every foreign key has an index, or comes first in a unique rule
- ✅ `env.py` and migration `0cb97a1a75ba`: tables, rules, indexes and default are all there. up →
  down → up works on a throwaway database, and it matches your models
- ✅ Tests by Claude, for you to review: `backend/tests/models/test_event.py` (8 tests)
- ✅ `make lint` passes, `make test` 68 passed
- ✅ Local database is on `0cb97a1a75ba`
<!-- notes:end -->
