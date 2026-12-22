# Postmortem: 10 seats, up to 22 tickets

- **Date:** 2026-12-22
- **Phase:** 1 (booking v0, naive on purpose)
- **Severity:** SEV1 if it had been a real sale. It happened on a laptop, with fake buyers

## Summary
200 buyers tried to buy the same 10 seats at the same moment. `POST /orders` sold between 16 and 22
tickets instead of 10, so several seats had two or more owners. We built booking without protection on
purpose, to see this happen. No real fan was affected.

## Timeline
| Time (IST) | Event |
|---|---|
| 20:48 | Task 18b closed, 104 tests pass. A small script with 10 buyers for 1 seat sells 10 tickets |
| 20:51 | Two try-out load tests, 200 buyers for 10 seats: 22 tickets (and 10 buyers get a `500`), then 19 |
| 21:12 | `contention.js`, all 200 buyers on one seat: 15 tickets for that seat |
| 21:13 | Buyers spread over 10 seats: 20 tickets sold |
| 21:14 | Three more runs: 18, 16 and 19 tickets for 10 seats |

## Impact (if this had been a real sale)
With 18 tickets sold for 10 seats at ₹1,500 each, 8 tickets are too many:
- ₹12,000 in refunds.
- For every double-sold seat, someone has to decide who keeps it. Both fans paid and both got a
  confirmation.
- Fans are turned away at the door, which costs SeatRush and the organizer their trust.

## Detection
Found by a load test we ran on purpose. In a real sale nothing would have alerted us, because every
double sale looks like a success (`201`). We would have found out at the venue, too late. A unique rule
in the database would have refused the second ticket and left an error in the logs.

## Root cause (5 whys)
1. Why did two fans get the same seat? Both requests saw it as available.
2. Why could both see that? Checking and marking are separate steps, and nothing stops a second buyer
   in between. Until A commits, B still reads the old status.
3. Why did the second sale go through? `mark_sold()` sets the seat to sold, whatever its status is now.
4. Why did the database accept the second ticket? No rule says "one ticket per seat".
5. Why didn't the tests catch it? They send one request at a time.

| Step | Buyer A | Buyer B | Seat A1 |
|---|---|---|---|
| 1 | Checks: available | | available |
| 2 | | Checks: available | available |
| 3 | Marks it sold, saves a ticket, commits | | sold |
| 4 | | Marks it sold again, saves a ticket, commits | sold, 2 tickets |

## What went well
- We found it on a laptop, before any real sale.
- Anyone can repeat it with one command: `make loadtest SCENARIO=contention`.
- We have numbers from before the fix, so we can prove later that the fix works.

## What went badly
- All 104 tests passed with this bug in the code. `global.md` already asks for concurrent booking tests,
  and 18b had none.
- Nothing warned us. We only saw the double sales by counting the tickets ourselves.
- In one try-out run, 10 of the 200 buyers got a `500`, because the app ran out of Redis connections.

## Action items
| Action | Type (prevent / detect / mitigate) | Done |
|---|---|---|
| Lock the seat while one buyer is buying it, so the next buyer waits and then sees "sold" (Phase 3) | prevent | |
| Unique rule in the database: one ticket per seat (Phase 3) | prevent, detect | |
| A test with many buyers for one seat at the same moment, together with the fix (Phase 3) | detect | |
| Run `contention.js` after the fix: exactly 10 sold, every time (Phase 3) | detect | |
| Choose the Redis and database pool sizes from load test numbers (Phase 2) | mitigate | |
