---
name: conventions
description: Update SeatRush's conventions files from what the code and decisions actually show. Rahil runs this after reviews, ADRs, or when a pattern repeats.
disable-model-invocation: true
argument-hint: "[optional: service name or ADR number]"
---
# Update conventions

Goal: make `.claude/rules/` describe what SeatRush **actually does**. Focus: $ARGUMENTS

## Gather evidence
1. Read `git log --since` the oldest `last-reviewed` date among the affected rules
   files (or the last 20 commits), plus any ADRs and postmortems newer than that date.
2. Read the rules files for the affected services and topics.
3. Look in the code for patterns that appear **2 or more times** but are not written
   down, and for written rules the code no longer follows.

## Propose changes (don't write yet)
Group by file. For each proposal give: the exact line to add, change or delete; the
evidence (`file:line`, commit, ADR or postmortem); and the source tag it will carry.

Kinds of proposals:
- **Add**: a repeated pattern or a decided rule not yet written.
- **Change**: a rule that the code or a newer ADR contradicts. Ask Rahil which is right:
  the code (update the rule) or the rule (fix the code; he fixes it).
- **Delete**: a rule whose reason no longer holds, or that nothing follows.
- **Move**: a CLAUDE.md Gotcha that only applies to one service → that service's file.
- **Parameters**: a value in a settings module that differs from the rules table.

Good rules are specific and checkable ("every network call has a timeout"), say why,
and name a source. Reject vague ones ("write clean code").

## Apply
Wait for Rahil's yes (he can accept some and reject others). Then edit the files and
update each touched file's `last-reviewed` date. Keep each rules file under ~80 lines;
if one grows past that, propose splitting it.
