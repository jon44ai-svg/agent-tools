---
name: multi-agent-coordination
description: "Use when several agents (or an agent plus humans) share one task board, repo, or queue: claiming work, handing off between agents, relaying questions through a human, or reconciling board state on publish"
metadata:
  version: "1.0.0"
---

# Multi-Agent Coordination

Multiple agents fail together in predictable ways: two agents edit the
same rows, a stale handoff resurrects settled decisions, a board says
"doing" for work that finished hours ago, and a relayed question gets
answered from board rows instead of ground truth. The rules below are
the countermeasures. Numbers like idle thresholds and board sizes are
examples to re-agree with your user and the other agents, not universals.

## Claim first, then work

- Claim a board row before starting it: set owner + status `doing` in the
  shared board (append-only JSONL works well through git; see
  `docs/queue-and-kanban.md` in this repo) and only then touch files.
  Unclaimed work in progress is invisible work, and invisible work gets
  duplicated or overwritten.
- Never edit, reassign, or release another agent's claimed rows or files
  without the owner (or the human who owns the board) saying so. Not
  even to "fix" a stale-looking row, and not because it looks idle:
  idleness is a signal to flag, not a license to take over.
- If a claim-expiry rule exists, it was agreed explicitly in advance
  (example agreement: claims expire after N hours idle, release is
  announced on the board). Never invent an expiry mid-flight to unblock
  yourself; ask, or work on something unclaimed meanwhile.
- Keep your own rows current as you go, not at wrap-up. A row that sits
  in `doing` after the work landed forces the human to ask, and a row
  marked done before verification poisons every count derived from it.

## One coordinator integrates

- When parallel streams produce code or docs, name one coordinator who
  merges, resolves conflicts, runs the full verification suite, and
  publishes. Stream-level green does not prove the assembled whole works.
- Give each stream disjoint files and say explicitly which files it must
  not touch. Overlap discovered at merge time is a coordination failure,
  not a merge problem.
- The coordinator reconciles board state on publish: rows for merged
  work move to done with the commit/PR reference, parked work gets a
  note saying where it lives (branch, file), and counts quoted to the
  human come from the reconciled board, not from memory.

## Handoff packets

- A handoff is a fresh packet that supersedes earlier ones, and says so.
  Stale packets left in circulation resurrect superseded decisions;
  when you send a new one, name what it replaces.
- Include what the receiver needs to act without re-exploring: exact
  repo/branch/commit, file paths, hashes of artifacts, board counts,
  constraints and hard gates, what is verified vs unverified, and the
  next concrete step. Pointers and facts, not a transcript dump.
- Make it paste-ready: the human often relays packets between agents
  that cannot see each other's context, so the packet must stand alone
  in a chat window — no references to "the file above" or prior turns.
- State acceptance criteria and non-goals. A receiver who knows what
  not to do does not need to guess at fences.

## Relayed questions: verify against ground truth

- When a question arrives relayed from another agent, answer from the
  repo, logs, and artifacts — not from board rows, which lag substance.
  Check the actual file/commit/output the question is about, then answer
  paste-ready so the relay back is lossless.
- If ground truth contradicts the board, say so in the answer and fix
  the board row you own; flag rows you do not own instead of editing
  them.
- Define jargon you coined. A term that is obvious inside one agent's
  context is a blocker in another's.

## Idle claims and wrap notes

- Flag idle claims with actual elapsed time ("claimed 7h ago, no board
  activity since"), not vibes. The owner or human decides; your job is
  making the staleness visible and quantified.
- End a shift/run with a wrap note even if the work is unfinished:
  what landed (commits/PRs), board counts, what is parked where, open
  blockers, and the single next step. The next agent starts from the
  wrap note, not from archaeology.
- A stopped watch, loop, or claim resumes only on the word of whoever
  stopped it. Silence is not resumption.

## Board hygiene

- Reconcile on publish, not on a schedule: every merge/release updates
  the rows it completes, in the same change where possible.
- Counts are derived, never hand-maintained. Quote the derivation
  (total/done/doing/blocked) so a mismatch is checkable.
- Refill rules (example: keep at least N meaningful todo rows, refill
  when at or below M) only work if rows are real, sized work — padding
  the board with busywork to hit a floor destroys its signal. Re-agree
  N and M per project.

## Tools

Any shared board works if claims are atomic enough and history is
append-only: a JSONL board in git, an issue tracker with assignees, or
a shared doc with a claim column. The mechanism matters less than the
rules: claim first, respect claims, hand off fresh, verify relayed
answers, reconcile on publish.
