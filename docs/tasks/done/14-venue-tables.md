# 14 — Venue tables: `venues`, `sections`, `seats`   ★★

**Goal:** three new tables, created by one migration: a venue has sections, a section has seats.
**Why it matters:** every ticket you sell later points at one of these seats. If the database
allows the same seat twice, no booking code can fix that.
**Roadmap:** Phase 1, first part of "Models + migrations". Phase 1 starts before the Phase 0
frontend (tasks 11 and 12), decided by Rahil on 2026-12-22.
**New dependencies:** none.

## Done when
- [x] `Venue`, `Section` and `Seat` models, one file each, in `backend/seatrush/models/`.
- [x] All three follow our data rules, like `User`: UUID made by Postgres, `created_at`,
      `updated_at`.
- [x] `venues`: name, city. `sections`: its venue, name. `seats`: its section, row (`"A"`),
      number (`12`).
- [x] The **database** refuses: a section without a venue, a seat without a section, the same
      section name twice in one venue, the same row + number twice in one section.
- [x] One migration creates all three, and its `downgrade()` removes them.
- [x] Proof: `upgrade head` → `downgrade -1` → `upgrade head` work.
- [x] `make lint` and `make test` pass. (Claude writes the tests.)

## Your steps
1. The three models. `models/user.py` is your pattern.
2. Tell Alembic about them in `alembic/env.py`.
3. Autogenerate the migration, then **read it line by line**.
4. Run the proof.

**Think first:**
- What should happen to the sections when someone deletes a venue? And once tickets are sold?
- Can two different venues both have a section called "Balcony"? What does that mean for the
  unique rule?

## Gotchas
- **Alembic only sees imported models.** `env.py` imports `User` for this reason.
- **A foreign key gets no index by itself in Postgres**, but a unique constraint does
  ([constraints](https://www.postgresql.org/docs/16/ddl-constraints.html)). An index on several
  columns works best when you filter on its **first** columns
  ([multicolumn indexes](https://www.postgresql.org/docs/16/indexes-multicolumn.html)). So the
  column order in your unique rule decides whether you need another index.

## Check yourself
```
docker compose exec backend alembic revision --autogenerate -m "create venue tables"
make migrate
docker compose exec postgres sh -c 'psql -U $POSTGRES_USER -d $POSTGRES_DB -c "\d seats"'
make lint && make test
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

You've written this model once already. Only two things are new: a column that points at another
table, and a rule that covers more than one column.
</details>
<details><summary>Level 2: concept + docs</summary>

- `ForeignKey` inside `mapped_column`, and `UniqueConstraint` in `__table_args__`:
  [SQLAlchemy constraints](https://docs.sqlalchemy.org/en/21/core/constraints.html)
- You don't need `relationship()` yet. Add it when a query needs it.
</details>
<details><summary>Level 3: shape</summary>

```
Venue     name, city
Section   venue_id → venues.id     name            unique: venue + name
Seat      section_id → sections.id row, number     unique: section + row + number
```
</details>

## Out of scope (next small tasks)
- The API to create a venue with its seats, and which user owns a venue.
- Events, prices, general admission, booking.

## Notes
<!-- notes:start -->
Closed 2026-12-22 14:34
- ✅ `Venue` is done: two cities can both have a "Town Hall". (Optional: name + city unique
  together, so the same venue can't be added twice)
- ✅ **Decision (Rahil): `CASCADE`** from venue to sections to seats, because they mean nothing
  without the venue. Tickets must **not** cascade (task 18): then Postgres refuses to delete a
  venue with sold tickets (tested)
- ✅ `Section` is done: unique on (venue, name), which also serves "all sections of this venue",
  so no extra index is needed. ruff and mypy pass
- ✅ `Seat` is done: unique on (section, row, number), which also serves "all seats of this
  section". ruff and mypy pass
- ✅ `env.py`: Alembic sees `venues`, `sections` and `seats` (`alembic check`)
- ✅ Migration `d38e6ffbd66b`: right tables, rules and order. up → down → up works on a
  throwaway database, and Alembic finds no difference with your models
- ✅ `make lint` passes, `make test` 48 passed, local database is on `d38e6ffbd66b`
- ✅ Tests by Claude, for you to review: `backend/tests/models/test_venue.py`

**For next time:** after `alembic revision --autogenerate`, run `ruff check --fix`, then
`ruff format` as a separate command. The first one exits with an error while long lines remain,
and only the second one fixes those.
<!-- notes:end -->
