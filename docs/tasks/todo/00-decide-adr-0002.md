# 00 — Decide ADR-0002 (repository structure)   ★

**Goal:** record the structure decision you already made, in your own words.
**Why it matters:** in six months you (or an interviewer) will ask "why by type and not by
domain?". An ADR is the answer written down while the reasons are fresh.
**Roadmap:** "Read `docs/PROJECT_STRUCTURE.md`; accept, change or reject ADR-0002".
**New dependencies:** none.

## Done when
- [ ] `docs/adr/0002-repository-structure.md` has a **Decision**: which option, one or two lines.
- [ ] **Reasoning** in your own words: why this option, which downside you accept, and
      what would make you change it.
- [ ] **Status** is `Accepted` with today's date.

## Your steps
1. Read Options A, B and C in the ADR (5 minutes).
2. Under `## Decision`, replace the comment with your choice.
3. Under `## Reasoning`, write 3–6 lines. No need to be formal.
4. Change the Status line.

## Check yourself
```
grep -n "Status\|Decision" -A2 docs/adr/0002-repository-structure.md
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Good reasoning names the trade-off you're accepting, not only the benefits.
</details>
<details><summary>Level 2: concept + docs</summary>

An ADR records context, decision and consequences, so a later reader knows *why*
([adr.github.io](https://adr.github.io/)). Option A's cons and the "How we'll know it was
wrong" section are already there to react to.
</details>
<details><summary>Level 3: shape</summary>

```
Decision: Option <X>: <one line>.
Reasoning:
- I chose it because <your experience / speed / familiarity>.
- I accept <the downside> because <why it's OK for now>.
- I'd revisit it if <the signal from "How we'll know it was wrong">.
```
</details>

## Notes
<!-- notes:start -->
(Claude writes here in watch mode.)
<!-- notes:end -->
