---
name: adr
description: Help Rahil write an Architecture Decision Record. He decides; Claude lays out options.
disable-model-invocation: true
argument-hint: "<decision topic>"
---
Topic: $ARGUMENTS

1. Ask Rahil which options he is considering. Wait.
2. Add any major option he missed (at most two).
3. For each option give trade-offs **at SeatRush's scale targets** (`docs/PRODUCT.md`):
   correctness, latency, operational burden, AWS cost, what he would learn.
4. Ask him to choose and explain his reasoning. **He decides, not you.**
5. Write `docs/adr/NNNN-<slug>.md` from `docs/adr/0000-template.md` with his decision
   and reasoning. Use the next free number.
6. List which rules files this decision should change, then suggest running
   `/conventions` to apply them.
