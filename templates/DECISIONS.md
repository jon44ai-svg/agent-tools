# Decisions log

Append-only. Never edit or delete an entry; supersede it with a new
timestamped entry that references the old one. Record open/unresolved
dilemmas and the agent's priors too — a prior written down can be checked
against reality later; a prior remembered cannot.

Entry format:

```
## YYYY-MM-DD HH:MM TZ — short title
- Question/dilemma: what had to be decided, and why now
- Options: A) ... B) ... C) ...
- Prior: what the agent expected / recommended, with confidence if useful
- Decision: what was chosen (or "open" if unresolved)
- Rationale: evidence, measurements, constraints
- Decided by: human / agent / both
- Status: active | superseded by <date/title> | open
- Revisit trigger: what evidence would change this (optional)
```

---

## 2026-01-01 09:00 UTC — Example: queue refill thresholds
- Question/dilemma: How deep should the task queue be kept so agents never
  starve, without minting busywork?
- Options: A) refill at ≤10 todo to ≥100 B) refill at ≤5 to ≥30
  C) refill only when empty
- Prior: A, if task completion is fast and several agents draw from the
  queue; B for a solo pairing.
- Decision: A for multi-agent runs, B otherwise.
- Rationale: refill must happen before starvation; depth beyond ~100 invites
  padding. See docs/queue-and-kanban.md.
- Decided by: both
- Status: active
- Revisit trigger: two consecutive refills that cannot reach target with
  meaningful work → re-scope the goal instead of padding.

## 2026-01-01 09:05 UTC — Example: open dilemma (unresolved)
- Question/dilemma: Which of two competing implementations to adopt?
- Options: A) incumbent, known limits B) challenger, unproven on target
  hardware
- Prior: B wins on paper (~60% confidence); on-device feel is the unknown.
- Decision: open — spike both on the real target with pre-registered
  go/no-go criteria before committing.
- Rationale: irreversible picks wait for evidence.
- Decided by: both
- Status: open
- Revisit trigger: spike results recorded here with labelled measurements.
