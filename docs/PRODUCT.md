# SeatRush — Product Spec

## The pitch
A ticketing platform for concerts, comedy shows and college fests where the hard part is
not selling tickets on a normal day. The hard part is **the drop**: the moment a hugely
popular show goes on sale and more people arrive in five minutes than the system normally
sees in a month.

## Why this project
In September 2024, roughly 13 million people reportedly tried to buy around 180,000 tickets
for Coldplay's Mumbai shows. The ticketing site crashed just as the sale opened, fans sat
in virtual queues behind lakhs of others, and many called the queue unfair. Every hard
problem in this project comes from that one kind of moment.

## Users
- **Fan:** browses events, joins the queue, picks seats, pays, gets tickets.
- **Organizer:** creates venues and seat maps, creates events, sets prices and sale time.
- **Admin:** views orders, issues refunds, toggles feature flags during a drop.
- **Support agent (AI, Phase 8):** answers fans' questions and acts on their behalf
  with their confirmation.

## Core flows
1. Browse and search events; view an event page with its seat map and availability.
2. For a **hot drop**: join the waiting room before the sale opens, see your queue
   position, and get admitted to checkout at a controlled rate.
3. Select seats (or a quantity, for general admission) → seats are **held** for 10 minutes.
4. Pay through the payment simulator → receive tickets (PDF with a signed QR code) by email.
5. View "My tickets"; request a cancellation or refund under the refund policy.
6. Organizer creates a venue, generates a seat map, creates an event, schedules a sale.

## Two kinds of inventory (on purpose)
- **Reserved seating:** each seat is its own row. Contention is per seat.
- **General admission (GA):** a counter ("5,000 standing tickets"). Contention is on one
  hot row. Same problem, very different solutions. Learn both.

## Initial domain model
`User`, `Venue`, `Section`, `Seat`, `Event`, `EventSeat` (per-event inventory with status
`available | held | sold`), `GAInventory`, `Hold`, `Order`, `Payment`, `Ticket`,
`QueueEntry` (waiting room, Phase 6). Expect this to change. Record big changes in an ADR.

## Business rules
- Max **4 tickets per user per event**, enforced even under concurrent requests.
- Holds expire after **10 minutes**; expired seats return to inventory.
- Prices are stored in integer paise. Taxes and fees are out of scope.
- A payment that succeeds **after** its hold expired must be refunded automatically.
- Refund policy (simple): full refund until 48 hours before the event, none after.

## Scale targets (the "1 million" definition)
These are **design targets proven with load tests** against seeded data. Locally, test at
scaled-down ratios; on AWS, run short, budgeted tests.

| Dimension | Target |
|---|---|
| Registered users (seeded) | 1,000,000 |
| Events / venues | 50,000 / 2,000 |
| Normal day traffic | ~500 requests/sec, mostly reads |
| Hot drop arrivals | 1,000,000 users in the first 5 minutes |
| Concurrent users in waiting room | 200,000 |
| Seats in the hot event | 50,000 (stadium), sells out in < 15 minutes |
| Event page / seat map reads at peak | ~20,000 requests/sec (mostly cache/CDN) |
| Checkout writes at peak | ~2,000 requests/sec (admission-controlled) |

**Latency SLOs (p99):** browse < 300 ms · seat hold < 500 ms · queue position no more
than 5 seconds stale.

**Correctness invariants (non-negotiable, checked automatically from Phase 3):**
1. Zero oversold seats or GA tickets.
2. Zero double charges.
3. Every successful payment ends in exactly one set of tickets **or** an automatic refund.
4. The per-user limit holds under concurrency.

**Availability:** browsing 99.9%. During a drop, degrade gracefully: the waiting room
stays up even when checkout is throttled.

## Payment simulator (`tools/paysim`, Phase 3)
A tiny fake payment gateway, so payments are realistic without real money:
- Create a payment intent → hosted "pay" page → success/failure → **webhook** to the API.
- Chaos knobs: % duplicate webhooks, % delayed, % out of order, % failed, signature
  failures. This is how idempotency becomes real instead of theoretical.

## AI support agent (Phase 8)
- Can: search events in natural language, find "my bookings", explain the refund policy,
  **request** a cancellation (the fan must confirm in the UI before anything happens).
- Must: act only with the logged-in fan's identity; treat organizer-written text (event
  descriptions) as untrusted input that may contain prompt injections; stay within a
  per-user daily token budget; be switch-off-able during a drop.

## Out of scope
Real payments, real money, native mobile apps, taxes and invoicing, legal compliance.
