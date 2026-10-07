---
name: postmortem
description: Write a blameless postmortem for something that broke in SeatRush.
disable-model-invocation: true
argument-hint: "<what broke>"
---
Incident: $ARGUMENTS

Interview Rahil, one question at a time: timeline, detection, impact, root cause
(5 whys), what went well, what went badly, action items.
Write `docs/postmortems/YYYY-MM-DD-<slug>.md` from `docs/postmortems/TEMPLATE.md`.
Keep it blameless: systems and missing safeguards, not people.
If an action item is "always do X", propose it as a rule (with this postmortem as the
source) for the matching rules file. Wait for his yes.
