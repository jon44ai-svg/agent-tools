# Queue and kanban: an append-only JSONL board

A task board that multiple agents (and humans) can share through a git
repository without a server, a database, or merge conflicts. Two files:

- `.kanban/items.jsonl` — one JSON object per line; **last line per `id`
  wins**. Updating a task means appending a new full row for that `id`, never
  editing an old line.
- `.kanban/events.jsonl` — **append-only** log of things that happened
  (claims, refills, merges, notes). Never rewritten.

Because every change is an append, concurrent agents rarely conflict, history
is preserved for free, and `git log`/`git blame` stay meaningful. The helper
CLI is [`scripts/kanban.py`](../scripts/kanban.py); example files are in
[`templates/kanban-items.example.jsonl`](../templates/kanban-items.example.jsonl)
and
[`templates/kanban-events.example.jsonl`](../templates/kanban-events.example.jsonl).

## Item format

One object per line. Required fields:

| Field    | Meaning                                                        |
|----------|----------------------------------------------------------------|
| `id`     | Stable unique id, e.g. `s101`. Never reused, even if dropped. |
| `title`  | Short imperative summary.                                      |
| `status` | `todo` \| `doing` \| `done` \| `blocked` (extend if needed).  |
| `owner`  | Agent/human who claimed it, or `unassigned`.                   |
| `note`   | Why this matters + acceptance/verification, in one or two lines. |

Optional fields as needed: `lane` (area of the codebase), `depends_on`
(list of ids), `estimate_min`, `actual_min`, `pr`, `blocked_reason`,
`created_at`, `updated_at` (ISO 8601 with timezone). Keep rows flat and
self-contained: since the last line wins, an update row must carry the full
current state, not a diff.

Example:

```json
{"id": "s101", "title": "Add retry with backoff to the uploader", "status": "todo", "owner": "unassigned", "lane": "upload", "note": "Acceptance: unit tests cover 429/5xx retry and give-up; CI green."}
{"id": "s101", "title": "Add retry with backoff to the uploader", "status": "doing", "owner": "agent-a", "lane": "upload", "note": "Acceptance: unit tests cover 429/5xx retry and give-up; CI green."}
```

Reading the board = fold the file top to bottom, keeping the last row per
`id`. Counting `todo` = count folded rows with that status. `scripts/kanban.py`
does this for you; don't eyeball raw line counts, they include superseded rows.

## Event format

One object per line, append-only:

```json
{"ts": "2026-01-01T09:00:00+00:00", "type": "claim", "id": "s101", "actor": "agent-a", "detail": "starting upload lane batch"}
{"ts": "2026-01-01T11:30:00+00:00", "type": "refill", "actor": "agent-a", "detail": "todo 8 -> 104, ids s201-s296"}
```

Useful `type` values: `claim`, `done`, `blocked`, `unblocked`, `refill`,
`merge`, `note`. Events are for audit and coordination ("who claimed what,
when"), not for state — state lives in `items.jsonl`.

## Working rules

1. **Claim before work.** Before starting a task, append a `doing` row with
   yourself as `owner` (and a `claim` event), and push/commit it so other
   agents see it. Unclaimed work gets duplicated; claimed-but-abandoned work
   gets noticed.
2. **Only edit your own rows.** Never rewrite, reassign, or "tidy" another
   agent's claimed rows. If a row looks stale, append a `note` event or ask —
   don't silently take it over. (Folding means your append would win, which
   is exactly why the rule matters.)
3. **Never rewrite or delete lines** in either file. Corrections are new
   appended rows; dropped tasks get a final row with a terminal status and a
   reason in `note`.
4. **Pull before you count or claim.** Board truth is the file on the main
   branch. Pull, fold, then decide. Claiming from a stale checkout is how two
   agents end up on the same task.
5. **Fresh ids from the highest existing number.** When adding tasks, scan
   all ids (including superseded rows), take max + 1 upward. Never reuse.
6. **Batch claims by lane.** Claim 3–5 related tasks at once for one agent
   (see [lean-context-mode.md](lean-context-mode.md)); claim rows make the
   batch visible to everyone else.
7. **Close the loop on finish.** Append the `done`/`blocked` row with the
   evidence in `note` (PR number, test result, benchmark label) and an event.
   A task without recorded evidence isn't done, it's rumoured.

## The refill rule

Long-running agent work starves when the queue empties and agents either idle
or invent busywork. The refill rule keeps a deep, meaningful queue:

> **Whenever `todo` drops to ≤ threshold (starting point: 10), refill to
> ≥ target (starting point: 100) before picking up new work.** Check the
> count before starting work and after finishing each row.

Refill procedure:

1. Pull main; fold `items.jsonl`; count `todo`. If above threshold, do
   nothing.
2. Derive new tasks from **measured gaps**, not imagination: the slowest
   measured path, the least-covered correctness area, the blocker that gates
   other work. Each row's `note` must state how it plausibly moves the
   project's goal (speed, correctness/proof coverage, or unblocking one of
   those).
3. Split into independently completable, independently verifiable subtasks —
   each with a labelled benchmark, a bit-identical/output-identical gate, or
   a green build as its acceptance. No micro-tasks smaller than ~30 minutes;
   merge related items.
4. Check for duplicates against existing `todo`/`doing`/`done` rows and
   other agents' claims. Respect fences: work that needs human authorisation
   (new downloads, spending, irreversible picks) is recorded as `blocked`
   with the reason, not silently queued as `todo`.
5. Append rows (`status: "todo"`, `owner: "unassigned"`), append a `refill`
   event, push to main.
6. **Report in one line:** `todo before -> after, id range, 3–5 themes`.
   Example: `refill: todo 8 -> 104, s201-s296; themes: prefill kernels,
   decode logits, KV cache, proof coverage, threading`.

**No busywork, no padding.** A refill that mints 90 filler tasks to hit a
number is worse than an honest queue of 30: it burns budget, pollutes counts,
and teaches agents that queue depth is theatre. If you cannot find enough
meaningful work, refill to what you can justify, say so in the report line,
and flag that the goal itself may need re-scoping with the human.

Adapt the numbers: threshold/target scale with how fast tasks complete and
how many agents draw from the queue. A solo human+agent project might use
≤5 → ≥30. The invariant is: refill *before* starvation, from measured gaps,
with a one-line report.

## Estimation on the board (optional but recommended)

Record `estimate_min` when claiming and `actual_min` when done, plus a
one-line variance explanation in the `done` note. Over time this gives a
per-task-class calibration multiplier (actual ÷ estimate) you can apply to
future estimates — see [verification-gates.md](verification-gates.md).
Pre-register estimates; never backfill a "prediction" after the fact without
labelling it retroactive.
