---
name: parallel-waves-and-estimation
description: "Use when executing any large task — staffing subagents, organizing waves/milestones/batches, estimating duration, tracking on a kanban, or shipping through a verification gate"
metadata:
  version: "1.0.0"
---

# Parallel Waves and Estimation

## Staff in parallel

- Agree a default subagent count with the user (3–10 per large task is a reasonable starting range); exceed it only when the user raises the cap for a specific pass.
- Split into independent streams with disjoint files/areas, each its own git worktree/branch for code; one coordinator integrates and verifies.
- Multiple projects can advance simultaneously; a user's one-line messages are pace, not disengagement. Use idle capacity for research/planning.
- Commit in logical chunks along the way when authorized.

## Organize as waves, milestones, batches

- Generate/rank candidates at scale if useful, but let the user do their own prioritization where they want it — never overwrite their placements; flag deltas against the agent's independent ranking instead.
- A batch start means **all** items in milestone order, scope snapshot frozen, idempotent — no silent cherry-picking.
- The user's felt priorities reorder a wave; say what moved and what parked, with a guard so parked work can't silently harm data.

## Estimate, then learn (scientific loop)

- Pre-register hypothesis + median and p10–p90 before starting; never fabricate a prior retroactively (label retroactive estimates as such, weight them less).
- Log actual wall/active minutes, variance ratio, explanation, category, one improvement action.
- Update a per task-class lognormal multiplier with Bayesian updating; quote model-adjusted ranges **with a clock finish time**; say when mid-flight scope additions move the finish.
- Expect raw parallel-agent estimates to be badly calibrated at first (in one tracked sample they ran ~3× too high, n=65; integration/release was the overrun class). Your numbers will differ — the point is to measure, not to borrow someone else's multiplier. Misses both ways happen — log them, don't hide them.
- Keep the kanban/board live: update on every status/field/task change; reconcile against reality regularly.

## Ship through gates, act inside them

- Verification gate pattern: all checks 100% green on the final head → merge/ship automatically → verify main/live content. Label advisory checks as advisory; never call running/skipped/failed green.
- **Advance approval is real approval.** Inside an agreed gate or ladder (auto-merge on green, haggle counters to a ceiling, automatic fallbacks), act without re-asking. Outside it, ask once with defaults. Re-asking permission already given costs more goodwill than acting.
- Verify the exact action end-to-end before promising it on a schedule. "Connected/armed" ≠ able to perform. If unverified, label it and have the fallback ready.
- CI-green/desktop checks are not "done" for device-facing work until verified at phone size / on the user's real device; say plainly what remains unverified.

## Anti-patterns

- Serial execution of parallelizable work; projects sitting silently idle awaiting an unsurfaced decision
- Promised deliverables slipping silently behind newer waves
- Point estimates without range/clock time; unlogged actuals
- Re-asking inside an agreed gate; promising timed autonomous actions on unverified access
- Overwriting the user's prioritization on re-seed
