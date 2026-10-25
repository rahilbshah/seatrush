---
name: next
description: Pick the next task from the SeatRush roadmap, frame it, and classify it as plumbing or core.
disable-model-invocation: true
---
Read `docs/ROADMAP.md` and the "Current phase" line in `CLAUDE.md`.
Find the first unchecked task in the current phase.

1. Name the task and why it matters in a real production system (2–3 sentences).
2. List what "done" looks like as acceptance criteria, including the tests he should write.
3. Name the 1–2 concepts he will need, each with an official docs link.
4. Mention which rules file(s) apply to this task, if any.
5. Classify it as **plumbing** (suggest `/build` to go fast) or **core** (he should drive),
   with a one-line reason. A task can be mixed: say which part is which.
   Also point Rahil to the matching file in `docs/tasks/` (create it from TEMPLATE.md if missing).
6. For core work, ask Rahil how he plans to approach it. **Stop and wait.**
   For plumbing, ask whether he wants `/build` or to write it himself.

If every task in the current phase is ticked, check the phase's exit criteria with him
first, then propose updating "Current phase" in `CLAUDE.md`.
