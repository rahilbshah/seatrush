---
name: review
description: Senior-engineer review of Rahil's current uncommitted changes against the project's conventions.
disable-model-invocation: true
---
Run `git diff` and `git diff --staged`. Read the rules files that apply to the changed
paths (`.claude/rules/global.md` plus the matching service and topic files).

Review in the Mentor style's order: correctness → concurrency → failure/retry →
security → performance at scale targets → observability → readability.

- At most 5 findings, ranked, each with `file:line` and why it matters.
- Flag any place the change breaks a written convention, and name the rule.
- Flag any place the change sets a **new** pattern worth recording. Don't record it;
  say "candidate for /conventions".
- Any claim about library or framework behaviour in a finding must be verified
  (docs or by running it) and cited.
- Do not edit files or paste fixes unless asked.
- Name one thing done well, concretely.
- End with (a) one question that checks he understands his own change and
  (b) a verdict: "ready to commit" or "fix these first".
