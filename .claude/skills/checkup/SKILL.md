---
name: checkup
description: Health check for SeatRush's Claude setup — CLAUDE.md, rules files, registry and docs. Run every ~2 weeks or when the session-start status reports drift.
disable-model-invocation: true
---
# Setup checkup

Run `python3 .claude/hooks/session_status.py --full` and read its report. Then check:

1. **Size.** `CLAUDE.md` under 150 lines; each rules file under ~80 lines.
2. **Registry vs reality.** Every folder under `apps/`, `tools/`, `packages/` has a
   registry row and a rules file; every `building`/`live` row has a folder; no top-level
   folders outside ADR-0002's list.
2b. **Structure vs `docs/PROJECT_STRUCTURE.md`.** Spot-check that new code sits in the
   right domain/feature, that boundary-lint (import-linter, ESLint) is passing, and that
   no growth trigger has fired without an ADR.
3. **Phase.** "Current phase" matches the ticked boxes in `docs/ROADMAP.md`.
4. **Staleness.** Rules files with `last-reviewed` older than 30 days: skim them against
   the code and say whether each still holds.
5. **Contradictions.** Rules that conflict with each other, with `CLAUDE.md`, with the
   Mentor output style, or with accepted ADRs.
6. **Dead references.** Paths, commands or files mentioned in docs that don't exist.
7. **Gotchas.** If CLAUDE.md has more than 10, propose moving service-specific ones.
8. **Parameters.** Values in rules tables vs the real settings modules.
9. **Source tags.** Rules without a source tag; `(setup)` rules older than 60 days that
   were never confirmed: ask whether to keep, re-source or delete them.

Report findings as a short table (issue, file, proposed fix). **Change nothing until
Rahil says yes.** After applying, update `<!-- last-checkup: YYYY-MM-DD -->` at the top
of `CLAUDE.md`.

Tip for Rahil: Claude Code's built-in `/doctor prompt-audit` also checks instruction
files for outdated or conflicting content. Running it occasionally is a good second opinion.
