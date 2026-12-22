# 18b — Booking v0: `POST /orders`, naive on purpose   ★★★

**Goal:** a logged-in fan buys up to 4 seats of an event in one request.
**Why it matters:** this is the heart of SeatRush. The simple version has a real bug: two buyers at
the same moment can get the same seat. You write it, watch it fail (task 19), then fix it (Phase 3).
**Roadmap:** Phase 1, "Booking v0".
**New dependencies:** none.

## The API
`POST /orders`, for logged-in users:
```json
{"event_id": "…", "seat_ids": ["…", "…"]}
```
Answer, `201`: `id`, `event_id`, `created_at`, `total_paise`, and `tickets` (each with `id`,
`seat_id`, `row`, `number`, `price_paise`).

| Problem | Answer |
|---|---|
| Not logged in | `401` |
| No seats, more than 4, or the same seat twice | `422` |
| Unknown event | `404 EVENT_NOT_FOUND` |
| Sale not open yet, or the show has started | `409 SALES_CLOSED` |
| More than 4 tickets for this event in total | `409 TICKET_LIMIT_REACHED` |
| A seat that isn't part of this event | `404 SEAT_NOT_FOUND` |
| Any seat that isn't `available` | `409 SEAT_UNAVAILABLE` |

## Decisions
- **All seats or none.** One unavailable seat refuses the whole order (proposed by Claude).
- **⚠️ Check-then-write, in separate steps, on purpose** (roadmap). Not safe for real users until
  Phase 3. The 4-ticket limit has the same weakness.
- **No payment yet.** Seats go straight to `sold` (roadmap).

## Done when
- [ ] `book_seats()` sells the seats and saves the order with one ticket per seat.
- [x] The errors above, in our error shape, and one transaction for everything.
- [ ] `make lint` and `make test` pass. (Claude writes the tests.)

## Your step
Write the body of `book_seats()` in `backend/seatrush/services/orders.py`, at the `TODO(human)`:

1. Read the seats.
2. Refuse if one is missing (`SeatNotFound`) or not available (`SeatUnavailable`).
3. Mark them as sold.
4. Save the order, then one ticket per seat, and return the order.

The queries are ready in `backend/seatrush/repositories/orders.py`: `get_seats_for_sale`,
`mark_sold`, `add_order`, `add_tickets`. The statuses are in `SeatStatus`
(`backend/seatrush/models/event_seat.py`).

**Think first:**
- `get_seats_for_sale` leaves out seats that aren't part of the event. How do you notice that?
- A ticket needs its order's `id`. When does that exist?
- Between which two of your steps can another buyer get in?

## Check yourself
```
cd backend && uv run pytest tests/routers/test_orders.py; cd ..
make lint && make test
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

`create_event()` in `services/events.py` has the same form: save the parent, use its `id` for the
children, and leave the commit to one place.
</details>
<details><summary>Level 2: concept</summary>

- Do all checks before the first write.
- `add_order` flushes, so `order.id` is filled in after it, without a commit.
- The price for each ticket comes with the seat, from `get_seats_for_sale`.
</details>

## Out of scope
- Fixing the race, holds, payments, cancelling (Phase 3). "My tickets" page (frontend).

## Notes
<!-- notes:start -->
Updated 15:59 (watch mode)
- ✅ Written by Claude, for you to review: schemas, router, `create_order()`, all queries,
  `SeatStatus` and 10 tests in `tests/routers/test_orders.py`
- ⏳ `book_seats()` is yours. Until then `make test` shows **6 failed, 98 passed**, and all six
  failures come from this function
- With a temporary version, since removed, all 104 passed

**Next step:** the `TODO(human)` in `backend/seatrush/services/orders.py`.
<!-- notes:end -->
