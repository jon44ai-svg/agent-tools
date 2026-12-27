# Requirements — <project name>

Every requirement the human stated, timestamped, in their words where
possible. Append new requirements; mark superseded ones, never silently
rewrite history. Link each requirement to the decision/task that implements
it.

## Format

```
### R<n> — short title (YYYY-MM-DD HH:MM TZ)
- Requirement: what was asked, verbatim if short
- Context: why / what prompted it
- Acceptance: how we will know it is met (test, measurement, felt check)
- Status: open | in progress (<task id>) | done (<evidence>) | superseded by R<m>
```

## Requirements

### R1 — Example requirement (2026-01-01 09:00 UTC)
- Requirement: "Classify all 100 candidate features myself, in batches."
- Context: Prioritization is the human's call; the agent proposes, the human
  disposes. Agent ranking is shown only as a delta, never an overwrite.
- Acceptance: 100/100 classified; placements persist across re-seeds;
  per-milestone counts reported.
- Status: open

### R2 — Example non-functional requirement (2026-01-01 09:05 UTC)
- Requirement: "It has to feel fast on my actual device, not just in CI."
- Context: Headless/desktop checks do not settle on-device feel.
- Acceptance: verified on the real target; outstanding on-device checks
  listed explicitly until done.
- Status: open

## Non-goals

Things explicitly out of scope, with the date they were ruled out — so they
are not re-proposed every session:

- Example: bundle-size optimization is not a decision criterion yet
  (2026-01-01). Revisit when: first public release.

## Open questions

Unresolved items awaiting a grill (see templates/GRILL.md). Each entry:
question, recommended default in brackets, date raised.

1. Example: deliverable form for one-off visualizations — importable file
   or published page? [importable file; never publish unasked]
