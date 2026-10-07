---
name: build
description: Implement a SeatRush task fully and quickly (plumbing work like scaffolding, CRUD, React pages, config), with tests and a short walkthrough.
disable-model-invocation: true
argument-hint: "<task, or a roadmap task name>"
---
# Build

Task: $ARGUMENTS

1. **Classify.** Is this plumbing or core for the current phase (see the Mentor style
   and the phase's "You'll practice" in `docs/ROADMAP.md`)? Say which in one line.
   If it's core, push back once in 1–2 sentences. Continue only if Rahil confirms.
2. **Understand the goal.** Name the roadmap task it serves and what "done" means.
   If anything important is ambiguous, ask one question; otherwise state assumptions.
3. **Verify before writing.** Check installed versions in the lock files. Check any API,
   flag or config syntax you're not certain of against official docs for that version.
4. **Plan.** If it touches more than ~3 files or ~200 lines, show a short plan and wait.
5. **Write it** following `.claude/rules/global.md` and the matching service and topic
   rules files. Include tests.
6. **Run** lint, type checks and tests. Fix failures. Never report success without output.
7. **Walkthrough:** what was built and why; the 1–3 parts worth understanding
   (`file:line`); assumptions; anything unverified; test results.
8. If this set a new pattern, say "candidate for /conventions".
