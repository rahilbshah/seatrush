# 16b — API: create an event with its prices and seats   ★★

**Goal:** one request creates an event, prices every section, and puts every seat of the venue on
sale.
**Why it matters:** this fills `event_seats`, the table everyone competes for in a sale. For a
stadium that is 50,000 rows, so how the rows are made matters.
**Roadmap:** Phase 1, "Organizer API", the event part.
**New dependencies:** none.

## The API
`POST /events`, for logged-in users:
```json
{
  "title": "Live in Mumbai",
  "venue_id": "…",
  "starts_at": "2027-03-05T20:00:00+05:30",
  "sales_open_at": "2027-02-01T10:00:00+05:30",
  "prices": [{"section_id": "…", "price_paise": 150000}]
}
```
Answer, `201`: the same fields plus `id`, `created_at` and `seat_count`. Times come back in UTC.

## Decisions (proposed by Claude, change what you disagree with)
- **Every section of the venue needs exactly one price.** Otherwise its seats could never be sold.
- **Highest price ₹1,00,000** (`10_000_000` paise), to catch typos.
- **A time without an offset is refused**, because we can't know which time zone was meant.
- **Any logged-in user can create an event for now**, as with venues. ⚠️ This must change before
  real users arrive.

## Done when
- [x] `copy_venue_seats()` adds one `event_seats` row per seat of **this** venue, in one query.
- [x] `POST /events` works as above, in one transaction. Errors use our error shape.
- [x] `make lint` and `make test` pass. (Claude writes the tests.)

## Your step
Write the body of `copy_venue_seats()` in `backend/seatrush/repositories/events.py`, at the
`TODO(human)`.

**Think first:**
- `seats` has no `venue_id`. How do you get from a seat to its venue?
- Each new row needs two values. One comes from the `seats` table. Where does the other come from?
- Which columns can you leave out, because the database fills them in?

## Check yourself
```
cd backend && uv run pytest tests/routers/test_events.py; cd ..
make lint && make test
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Write it as plain SQL first: a `SELECT` that returns the rows you want to insert. Try it in
TablePro. Then put the `INSERT` in front of it.
</details>
<details><summary>Level 2: concept + docs</summary>

- SQLAlchemy's name for this is
  [`Insert.from_select`](https://docs.sqlalchemy.org/en/21/core/dml.html#sqlalchemy.sql.expression.Insert.from_select):
  the column names, then the select.
- A fixed Python value can be a column of a select: `literal(...)`.
</details>

## Out of scope
- Organizer accounts. Listing or changing events (task 17). Holding and buying seats (task 18).

## Notes
<!-- notes:start -->
Closed 2026-12-22 15:29
- ✅ `copy_venue_seats()` written by Rahil: one `INSERT ... SELECT`
- ✅ Schemas, router, service, the other repository functions and 12 tests written by Claude
- ✅ `make lint` passes, `make test` 80 passed. A 50,000-seat event took 0.31 to 0.38 s
- ⚠️ Still open: any logged-in user can create an event. Organizer accounts come later
- The `SeatStatus` enum moves to task 18, where the code first changes a status
<!-- notes:end -->
