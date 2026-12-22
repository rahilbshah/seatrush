# 19 — Load test: 200 buyers, 10 seats   ★★★

**Goal:** a k6 script that makes `POST /orders` oversell, and the numbers to prove it.
**Why it matters:** in Phase 3 you fix the race, and this same script proves the fix works.
**Roadmap:** Phase 1, `loadtest/contention.js` and "Break it".
**New tool:** k6 2.4.0, installed with Homebrew.

## What is ready (written by Claude)
- `loadtest/lib/sale.js`: `prepareSale()` makes 200 logged-in users and a fresh event with 10 seats,
  through the API. It runs again for every test, so each run starts with unsold seats.
- `loadtest/oversold.sql`: counts the tickets per seat of the newest load test event.
- `make loadtest SCENARIO=contention`: runs k6, then that count.
- ⚠️ It writes to your local database: users `loadtest-1` to `loadtest-200` stay, and each run adds a
  venue "Load test hall" and an event "Load test".

## Your step
Fill in the four TODOs in `loadtest/contention.js`:
1. `options`: 200 virtual users, each buying exactly once.
2. Pick this buyer's session and seat, so that all 10 seats get about 20 buyers each.
3. Send `POST /orders` as that buyer: JSON body, JSON header, session cookie.
4. Check the answer. "Refused" is a correct answer here, so count it apart from real errors.

**Think first:**
- Which status codes are normal in this test, and which should never happen?
- How does a virtual user know which one it is?

## Done when
- [x] `make loadtest SCENARIO=contention` runs 200 buyers and shows sold, refused and errors apart.
- [x] The count shows more tickets than seats.
- [x] You can explain, step by step, how two requests got the same seat (Phase 1 exit criteria).
- [x] The first postmortem is written: type `/postmortem oversold seats`.

## Check yourself
```
make up
make loadtest SCENARIO=contention
```
Run it a few times: the numbers change every time. Why?

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Without `options`, k6 runs one user once. Get that single buyer working first, then add the crowd.
</details>
<details><summary>Level 2: concept + docs</summary>

- [Per VU iterations](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/per-vu-iterations/):
  the executor where each user does a fixed number of rounds.
- [Execution context variables](https://grafana.com/docs/k6/latest/using-k6/execution-context-variables/):
  `__VU` is the number of the current user. Look at where it starts counting.
- [Cookies](https://grafana.com/docs/k6/latest/using-k6/cookies/): sending one with a request.
- [Checks](https://grafana.com/docs/k6/latest/using-k6/checks/).
</details>

## Out of scope
- Fixing the race (Phase 3). Tuning connection pools and dashboards (Phase 2).

## Notes
<!-- notes:start -->
Closed 2026-12-22 21:32
- ✅ Helper, count query, `make loadtest` and k6 are ready, tried with a throwaway script
- ✅ TODO 1: k6 says `1 iterations for each of 200 VUs`, exactly right
- ✅ TODO 2: `%` spreads the buyers, about 20 per seat
- ✅ TODO 3: `POST /orders` is right
- ✅ TODO 4: three counters and one check. Sold, refused and errors are counted apart
- 🎉 **It oversells every time.** 200 buyers, 10 seats:

| Run | Sold | Refused | Seats sold more than once | Most tickets for one seat |
|---|---|---|---|---|
| 1 | 18 | 182 | 5 | 4 |
| 2 | 16 | 184 | 4 | 4 |
| 3 | 19 | 181 | 7 | 3 |

- `orders_errors` only shows up in the k6 result when there is at least one error
- ✅ Rahil explained the race: both clerks check before either one updates, so B sells a seat that A
  has just sold
- ✅ Postmortem from Rahil's answers: `docs/postmortems/2026-12-22-oversold-seats.md`
- ✅ Project docs for `loadtest/` written
<!-- notes:end -->
