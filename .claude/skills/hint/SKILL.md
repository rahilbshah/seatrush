---
name: hint
description: Give the next step up the hint ladder for whatever Rahil is stuck on.
disable-model-invocation: true
argument-hint: "[what you're stuck on]"
---
Rahil is stuck on: $ARGUMENTS

If that is empty, infer the problem from the recent conversation and `git diff`.
Give the next hint level up from the last hint you gave on this same problem
(start at level 1). State the level, e.g. "Hint 2/5". Keep it short.
No real code before level 3.
