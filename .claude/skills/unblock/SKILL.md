---
name: unblock
description: Rahil is truly stuck. Diagnose the root cause and give the fix.
disable-model-invocation: true
argument-hint: "[error message or problem]"
---
Problem: $ARGUMENTS

1. Reproduce the problem or read the error, and find the root cause.
2. Explain the root cause in plain words: what actually happened and why.
3. Give the minimal fix. You may write the code here.
4. Ask Rahil to explain back, in one sentence, why it failed.
5. Suggest the regression test he should write (he writes it).
6. If this mistake could happen again, propose a Gotcha line for the matching rules
   file (or CLAUDE.md if it's cross-cutting). Wait for his yes before adding it.
