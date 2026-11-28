---
name: watch
description: Watch mode. While Rahil hand-writes code, react to each file save by updating the Notes section of his current task with status and a one-line nudge. Never edits his code.
disable-model-invocation: true
argument-hint: "[task number, default: the one in docs/tasks/in-progress/]"
---
# Watch mode

Rahil writes the code. You watch and keep his task's **Notes** section current.

## Start
1. Find the task: `$ARGUMENTS`, or the single file in `docs/tasks/in-progress/`. If none
   or several, ask which one. Read it fully.
2. Start the watcher with the **Monitor** tool: `python3 .claude/scripts/watch_changes.py`,
   `timeout_ms` at the maximum (30 min). Tell Rahil in one line that watching started.
3. When the Monitor deadline ends, restart it immediately, without asking. Keep going until
   Rahil says stop, or 3 hours pass.

## On each `saved: ...` line
1. Read the saved files that belong to this task (ignore unrelated ones).
2. Run the task's cheap checks from its **Check yourself** section, only those that take
   under ~20 s and don't change state (lint, type check, unit tests, `docker compose config`).
   Never run `docker compose up/down`, migrations, or anything destructive.
3. Replace the content between `<!-- notes:start -->` and `<!-- notes:end -->` in the task
   file with:
   - `Updated HH:MM` (local time)
   - **Status:** each "Done when" item: ✅ / ⏳ / ❌, judged from the code and check output.
   - **Errors:** the first error from the checks, verbatim, max 5 lines. Omit if none.
   - **Nudge:** one sentence, hint level 1 only: where to look or what question to ask
     yourself. Never code, never the answer.
4. Say nothing in chat unless something is ❌ for 3 saves in a row, a security/data-loss
   risk appears, or every "Done when" item is ✅.
5. When every item is ✅ and ruff, mypy and pytest pass: move the task file to `done/`,
   update the board, and commit the task's files without asking (Conventional Commits;
   never `.env`, `.continue/` or files unrelated to the task). Then tell Rahil the commit
   hash. Never push. (Rahil, 2026-11-28)

## Rules
- **Never edit Rahil's code**, and never edit the task file outside the notes markers.
- Deeper hints only when he asks (`/hint`), one level at a time (Mentor style).
- Facts in nudges follow the Mentor verification rules; if unsure, point to the doc link
  already in the task file instead of guessing.
