# Multi-agent coordination: claims, handoffs, and board hygiene

A longer guide to running several agents — different harnesses, models,
or sessions, often relayed through one human — on one body of work
without duplicated effort, overwritten rows, or stale decisions. The
short playbook is the `multi-agent-coordination` skill; this doc adds
the mechanics. Thresholds and counts below are examples to re-agree
with your user and the other agents.

## The board is the shared memory

Agents that cannot see each other's context coordinate through shared
artifacts, and the task board is the load-bearing one. An append-only
JSONL board in git works well: one object per line, last line per `id`
wins, an append-only events log beside it, no server and no merge
conflicts in practice. Schema and helper CLI:
[queue-and-kanban.md](queue-and-kanban.md), example files in
[`templates/kanban-items.example.jsonl`](../templates/kanban-items.example.jsonl)
and
[`templates/kanban-events.example.jsonl`](../templates/kanban-events.example.jsonl).

Minimum fields per row: `id` (stable, never reused), `title`, `status`
(todo/doing/done/blocked), `owner`, and a `note` carrying acceptance
criteria. Add `claimed_at` / `updated_at` timestamps if idle detection
matters — you cannot flag elapsed time you never recorded.

## Claim-first protocol

1. Pick an unclaimed todo row (or create one for new work).
2. Append the claim: owner = you, status = doing, timestamp. Push/commit
   the board change before starting substantive work, so the claim is
   visible to everyone else.
3. Work only inside the claimed scope. Discovering adjacent work means
   adding a row, not silently expanding yours.
4. Update the row as state changes: blocked (with the blocker named),
   parked (with where it lives), done (with commit/PR/evidence).

Rules that protect other agents' work:

- **Never edit or release another agent's claimed rows or files**
  without the owner or the human board-owner agreeing. This includes
  "helpful" fixes to stale rows. Flag, don't touch.
- **Idle is a flag, not a takeover.** Report idle claims with elapsed
  time since last board activity. Example agreement: flag at 4 hours,
  human decides at 24. Whatever the numbers, they are agreed in
  advance; an agent that invents an expiry to unblock itself breaks
  the protocol for everyone.
- **Your own rows stay current.** The most common board failure is not
  conflict but lag: finished work sitting in `doing`, forcing the human
  to poll. Reconcile your rows when you publish, every time.

## One coordinator integrates

Parallel streams need disjoint file ownership and a named coordinator
who merges, resolves conflicts, runs full verification, publishes, and
reconciles the board. Brief each stream with: outcome, files owned,
files not to touch, binding decisions, verification to run, and the
exact authorization limits. The coordinator exercises cross-stream
paths end to end in the assembled result; per-stream green is necessary
and not sufficient.

## Handoff packets

A handoff packet lets the receiver act without re-exploring,
re-deciding, or re-verifying. Packets are **fresh and superseding**:
each new packet names the one it replaces, and stale packets are
retired explicitly, because a relayed old packet resurrects settled
decisions. Packets are **paste-ready**: the human is often the
transport between agents, so the packet stands alone in a chat window.

Checklist:

- [ ] Task in one or two sentences; queue ids and their claim state
- [ ] Acceptance criteria + verification method; explicit non-goals
- [ ] Repo / branch / commit; worktree path if any
- [ ] Board counts (todo/doing/done/blocked) at handoff; refill needed?
- [ ] Verified so far, with evidence (CI state, test counts, labelled
      benchmark numbers)
- [ ] Unverified / outstanding, labelled as such
- [ ] Settled decisions with one-line rationale — do not re-litigate
- [ ] Open dilemmas: options, current prior, settling evidence
- [ ] Constraints and hard gates (budget, deadlines, forbidden routes)
- [ ] Artifact hashes and exact paths for anything handed over
- [ ] Files to read first, in order; files not to touch (claimed work)
- [ ] The single next concrete step
- [ ] What this packet supersedes

Template: [`templates/HANDOFF.md`](../templates/HANDOFF.md). Keep it
slim — facts and pointers, not a transcript. No secrets or personal
data in packets; reference where credentials live, never their values.

## Relayed questions

When the human relays a question from another agent, answer from ground
truth — the repo, logs, and artifacts — not from board rows, which lag
substance. Verify the actual file/commit/output in question, answer
paste-ready so the relay back is lossless, and define any jargon you
coined. If ground truth contradicts the board, say so, fix rows you
own, and flag rows you don't.

## Wrap notes

End every shift, run, or overnight stretch with a wrap note, finished
or not:

- What landed: commits, PRs, releases, with verification state
- Board counts after reconciliation; rows parked and where
- Blockers and who/what unblocks them
- Claims you still hold and their expected next activity
- The next step, singular and concrete

The next agent — possibly you, with no memory of this session — starts
from the wrap note. Write it for that reader.

## Failure modes this prevents

| Failure | Countermeasure |
|---|---|
| Two agents implement the same row | Claim-first, claims pushed before work |
| Agent "fixes" another's stale row, clobbering live work | Never edit others' claims; flag with elapsed time |
| Stale handoff resurrects a settled decision | Fresh superseding packets, named replacements |
| Relayed answer quotes board rows that lag reality | Verify against repo/logs, answer paste-ready |
| Board counts drift from merged reality | Coordinator reconciles on publish; counts derived |
| Finished work invisible, human polls for status | Own rows updated as state changes; wrap notes |
| Board padded with busywork to hit a refill floor | Rows are real sized work; floor re-agreed per project |
| Stopped loop quietly resumes | Resumption only on the stopper's word |
