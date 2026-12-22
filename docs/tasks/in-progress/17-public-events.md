# 17 — Public API: list events, event page, seat map   ★★

**Goal:** fans can browse events, open one, and see which seats are free, without logging in.
**Why it matters:** the seat map will be the busiest read when a sale opens (~20,000 event page and
seat map reads per second at peak, `docs/PRODUCT.md`).
**Roadmap:** Phase 1, "Public API: list events, event detail, seat map".
**New dependencies:** none.

## The API (no login needed)
| Request | Answer |
|---|---|
| `GET /events?page=1&page_size=20` | Upcoming events, soonest first, plus `total` |
| `GET /events/{event_id}` | The event, its venue, and each section with its price |
| `GET /events/{event_id}/sections/{section_id}/seats` | Every seat of that section: `seat_id`, `row`, `number`, `status` |

## Decisions (proposed by Claude, change what you disagree with)
- **The seat map is per section, not per event.** Measured with 50,000 seats:

  | | Query | JSON | Gzipped |
  |---|---|---|---|
  | Whole event | 83 ms | 4.70 MB | 1.31 MB |
  | One section (2,500 seats) | 7 ms | 0.23 MB | 0.07 MB |

- **The price is on the event page**, once per section, so the seat map doesn't repeat it.
- **Page size:** 20 by default, 100 at most. Page numbers for now; Phase 2 replaces them.
- **Events that have started leave the list**, but their page still opens.

## Done when
- [ ] `get_seat_map()` returns the seats of one section for one event, in order.
- [x] The three endpoints work as above. Unknown event or section → `404` in our error shape.
- [ ] `make lint` and `make test` pass. (Claude writes the tests.)

## Your step
Write the body of `get_seat_map()` at the end of `backend/seatrush/repositories/events.py`, at the
`TODO(human)`.

**Think first:**
- Two tables hold what you need. Which one knows `row` and `number`, and which one knows `status`?
- The same seat is listed for many events. What happens to the map if you forget the event filter?

## Check yourself
```
cd backend && uv run pytest tests/routers/test_events.py; cd ..
make lint && make test
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

It has the same parts as your `copy_venue_seats()` select: a join and a filter. This time there are
two filters and an order, and you return the rows.
</details>
<details><summary>Level 2: concept + docs</summary>

- Selecting columns from two joined tables gives one row per match
  ([select guide](https://docs.sqlalchemy.org/en/21/orm/queryguide/select.html)).
- `get_priced_sections()`, just above, returns joined rows as a list of tuples.
</details>

## Out of scope
- Search and filters. Caching and indexes (Phase 2). Free seats per section. Booking (task 18).

## Notes
<!-- notes:start -->
Updated 15:31 (watch mode)
- ✅ Written by Claude, for you to review: `core/pagination.py`, schemas, router, service, the other
  queries and 8 new tests in `tests/routers/test_events.py`
- ⏳ `get_seat_map()` is yours. Until then `make test` shows **2 failed, 86 passed**, and both
  failures come from this function
- With a temporary version, since removed, all 88 passed

**Next step:** the `TODO(human)` at the end of `backend/seatrush/repositories/events.py`.
<!-- notes:end -->
