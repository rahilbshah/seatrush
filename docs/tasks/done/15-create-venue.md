# 15 — API: create a venue with its seats   ★★

**Goal:** one request creates a venue, its sections and every seat.
**Why it matters:** an organizer describes a hall in a few numbers, and the system makes thousands
of rows from it. All of them must be saved, or none.
**Roadmap:** Phase 1, "Organizer API: create a venue with a seat-map generator".
**New dependencies:** none.

## The API
`POST /venues`, for logged-in users:
```json
{
  "name": "Town Hall",
  "city": "Mumbai",
  "sections": [
    {"name": "Balcony", "rows": 10, "seats_per_row": 20},
    {"name": "Stalls", "rows": 26, "seats_per_row": 50}
  ]
}
```
Answer, `201`:
```json
{
  "id": "…", "name": "Town Hall", "city": "Mumbai", "created_at": "…",
  "sections": [
    {"id": "…", "name": "Balcony", "seat_count": 200},
    {"id": "…", "name": "Stalls", "seat_count": 1300}
  ]
}
```

## Decisions (proposed, change what you disagree with)
- **Rows are letters, A to Z**, so at most 26 rows per section. Numbers start at 1.
- **Limits:** 1 to 50 sections, 1 to 100 seats per row, and at most **50,000 seats** per venue
  (the stadium in `docs/PRODUCT.md`). Without a limit, one request could fill the database.
- **Any logged-in user can create a venue for now.** There are no organizer accounts yet. ⚠️ This
  must change before real users arrive.

## Done when
- [x] `POST /venues` creates the venue, sections and seats, and answers as above.
- [x] Not logged in → `401`. Input outside the limits, an empty name, or the same section name
      twice → `422`. Both use our error shape.
- [x] Everything is saved in **one transaction**: if any part fails, nothing is saved.
- [x] 50,000 seats take about a second or less on your Mac.
- [x] Layers as in auth: router → service → repository.
- [x] `make lint` and `make test` pass. (Claude writes the tests.)

## Your steps
1. `schemas/venues.py`: the request, with its limits, and the response.
2. `repositories/venues.py`: add a venue, add sections, insert many seats.
3. `services/venues.py`: build the seats, save everything, commit once.
4. `routers/venues.py`, then register it in `main.py`.

**Think first:**
- A section needs its venue's `id`, but Postgres makes that `id`. How do you get it **before** the
  commit?
- Where does the 50,000 limit belong: on one field, or on the whole request?

## Gotchas (measured 2026-12-22, throwaway Postgres 16 on your Mac)
| How the seats are inserted | 5,000 seats | 50,000 seats |
|---|---|---|
| `add` + `flush`, one by one | 0.99 s | not measured |
| `add_all`, then `flush` | 0.68 s | **6.41 s** |
| one `insert(Seat)` with a list of dicts | 0.04 s | **0.44 s** |

- `add_all` looks like one operation, but it sent one statement **per seat** here.
- The app stops any single statement after 2 seconds (`command_timeout` in `core/database.py`).

## Check yourself
```
curl -s -c /tmp/sr.txt localhost:8000/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"<your test user>","password":"<its password>"}'
curl -i -b /tmp/sr.txt localhost:8000/venues -H 'Content-Type: application/json' \
  -d '{"name":"Town Hall","city":"Mumbai","sections":[{"name":"Balcony","rows":10,"seats_per_row":20}]}'
make lint && make test
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Your register code already has every layer you need. The only new parts are a list inside the
request, and many rows instead of one.
</details>
<details><summary>Level 2: concept + docs</summary>

- Limits on numbers and lists: `Field(ge=..., le=...)`, `Field(min_length=..., max_length=...)`.
  A rule across several fields: `model_validator`
  ([Pydantic validators](https://docs.pydantic.dev/latest/concepts/validators/)).
- `flush()` sends the rows to Postgres inside the transaction, without committing.
- Many rows at once: `await db.execute(insert(Seat), list_of_dicts)`
  ([bulk insert](https://docs.sqlalchemy.org/en/21/orm/queryguide/dml.html)).
- `CurrentUser` in `routers/auth.py` already makes a route need a login.
</details>
<details><summary>Level 3: shape</summary>

```
service create_venue(db, data)
  save the venue                      → now it has an id
  save its sections                   → now they have ids
  for each section, row, number       → one dict per seat
  insert all seats in one go
  commit once
  return the venue, plus the seat count per section
```
</details>

## Out of scope
- Organizer accounts and who owns a venue. Listing, changing or deleting venues. Events (task 16).

## Notes
<!-- notes:start -->
Closed 2026-12-22 14:38
- ✅ `build_seats()` written by Rahil, right on the first try
- ✅ Schemas, repository, router, service steps and tests written by Claude at Rahil's request
- ✅ `make lint` passes, `make test` 60 passed. A 50,000-seat venue took 0.47 s (measured with
  Claude's temporary version of `build_seats()`)
- ⚠️ Still open: any logged-in user can create a venue. Organizer accounts come later
<!-- notes:end -->
