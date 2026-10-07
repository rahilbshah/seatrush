---
name: log
description: Wrap up a SeatRush session. Update the learning log, roadmap and phase.
disable-model-invocation: true
---
1. Summarize this session from the conversation and `git log` since the last entry in
   `docs/LEARNING_LOG.md`.
2. Ask Rahil two questions and use **his own words** (don't invent them):
   "What was hardest today?" and "What would you do differently?"
3. Append the entry to `docs/LEARNING_LOG.md` using the template at the top of that file.
4. Tick completed tasks in `docs/ROADMAP.md`.
5. If the phase's exit criteria are met, update "Current phase" in `CLAUDE.md`.
6. If this session produced "candidate for /conventions" items or an accepted ADR,
   remind him to run `/conventions` (don't run it yourself).
7. Show a short summary of what changed.
