# 18a — Order tables: `orders` and `tickets`   ★★

**Goal:** two tables, one migration: who bought something for which event, and one row per seat
they bought.
**Why it matters:** these rows are what people paid for. They must never disappear because someone
deleted something else.
**Roadmap:** Phase 1, "Models + migrations", the order and ticket part.
**New dependencies:** none.

## Decisions (2026-12-22)
- **A ticket stores the price that was paid** (`price_paise`), because organizers change prices
  after some tickets are sold (Rahil).
- **⚠️ No unique rule on the ticket's seat, on purpose** (Rahil). Two tickets for one seat are
  possible until Phase 3, so that task 19 can show the overselling. Not safe for real users.
- **A ticket points at an `event_seats` row**, which already says which event and which seat
  (proposed by Claude).
- **No total and no status on the order yet.** The total is the sum of its tickets. Statuses come
  with payments in Phase 3 (proposed by Claude).

## Done when
- [ ] `Order` and `Ticket` models, one file each. UUID and timestamps as usual.
- [ ] `orders`: its user, its event.
- [ ] `tickets`: its order, its event seat, `price_paise`.
- [ ] The **database** refuses:
      - a negative price
      - deleting a user or an event that has orders
      - deleting an order that has tickets
- [ ] Every foreign key has an index (`migrations.md`). There is no unique rule here to cover one.
- [ ] One migration; `upgrade` → `downgrade` → `upgrade` works.
- [ ] `make lint` and `make test` pass. (Claude writes the tests.)

## Your steps
1. `models/order.py`, then `models/ticket.py`.
2. Import them in `alembic/env.py`.
3. Generate the migration, format it, read it, `make migrate`.

**Think first:**
- Deleting an event deletes its `event_seats`. Should it ever delete tickets too? What does that
  mean for `ondelete` in these two tables?

## Gotchas (tested 2026-12-22 on a throwaway Postgres 16)
- With no `ondelete` on any of these links, deleting an event that has a sold ticket failed with
  `violates foreign key constraint`. That stays true through the `event_seats` link alone.
- Two tickets for the same event seat were both accepted, as decided above.

## Check yourself
```
docker compose exec backend alembic revision --autogenerate -m "create order tables"
cd backend && uv run ruff check --fix alembic; uv run ruff format alembic; cd ..
make migrate
make lint && make test
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

`EventSection` has every part you need: two links, a price and its check rule.
</details>
<details><summary>Level 2: concept + docs</summary>

- [Foreign keys in PostgreSQL 16](https://www.postgresql.org/docs/16/ddl-constraints.html#DDL-CONSTRAINTS-FK):
  what happens on delete, with and without `CASCADE`.
</details>

## Out of scope
- `POST /orders` (18b). Holds, payments, order statuses and the 4-ticket limit under load (Phase 3).
  Standing tickets (`ga_inventory`).

## Notes
<!-- notes:start -->
Updated 15:39 (watch mode)
- ⏳ `Order` · ⏳ `Ticket` · ⏳ `env.py` · ⏳ migration

**Next step:** `backend/seatrush/models/order.py`.
<!-- notes:end -->
