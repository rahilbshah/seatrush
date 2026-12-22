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
- [x] `book_seats()` sells the seats and saves the order with one ticket per seat.
- [x] The errors above, in our error shape, and one transaction for everything.
- [x] `make lint` and `make test` pass. (Claude writes the tests.)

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
Closed 2026-12-22 20:48
- ✅ `book_seats()` written by Rahil, with example code from Claude for parts of it. Schemas, router,
  `create_order()`, queries, `SeatStatus` and 10 tests written by Claude
- ✅ `make lint` passes, `make test` 104 passed
- ⚠️ Overselling confirmed with a small script: 10 buyers at the same moment, 1 seat → 10 orders and
  10 tickets. On purpose: task 19 shows it under load, Phase 3 fixes it
<!-- notes:end -->
