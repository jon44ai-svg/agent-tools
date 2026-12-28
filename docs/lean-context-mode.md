# Lean context mode

How to run many subagents (or many sessions) without spending most of your
budget re-reading context. Written for Muse agents, but the rules apply to
any agent harness that spawns child agents, forks conversations, or replays
history into each new session.

## Why this exists: the measured shape of the cost

In one measured multi-agent run, aggregate usage was roughly **280 units of
input for every 1 unit of output**. The average child agent consumed on the
order of millions of raw input tokens to complete about one task, and output
was a rounding error by comparison.

That ratio is the whole lesson, and it generalizes:

- **Input/context is the cost; output is negligible.** Optimizing for shorter
  replies while spawning fresh agents that each re-read the repo, the board,
  and the coordinator's history is optimizing the wrong term.
- **Every spawn re-pays fixed context.** If child agents inherit the parent
  conversation, a bloated coordinator makes every child expensive before it
  does any work. If they don't inherit, each child re-explores the codebase
  from scratch instead. Either way there is a fixed cost per agent, and it
  dominates small tasks.
- **Raw input recounts cached context on every call**, so raw totals overstate
  metered cost — but the *shape* (which activities dominate, what a task costs
  relative to a budget window) is still readable from raw numbers. Track the
  share, not just the absolute.

Corollary: the cheapest token is the one never loaded. The second cheapest is
the one loaded once and amortized over many tasks.

## The rules

### 1. Batch tasks per agent

Give each child agent **3–5 related tasks** (same lane, same files, same
verification method), done sequentially in one worktree/branch where safe.

- Set a per-task budget target and work backwards. Example starting point:
  aim for each completed task to cost no more than roughly a third of what a
  single-task agent costs today. If one agent costs `C` fixed + `w` per task,
  batching `n` tasks costs `C + n·w` instead of `n·(C + w)`.
- Never spawn a fresh agent for a single small task (say, under ~30 minutes of
  work) — bundle it with neighbours or do it in the coordinator.
- Don't mint micro-tasks in the queue either (see
  [queue-and-kanban.md](queue-and-kanban.md)): merge related items at refill
  time so the queue's granularity matches the batching rule.

### 2. Slim briefs, slim coordinator

A child brief should fit in roughly **1–2k tokens**: task IDs, exact files to
touch/read, acceptance criteria, how to verify (including benchmark labels,
see [verification-gates.md](verification-gates.md)), non-goals, and the
claim/merge protocol in one line.

- No board dumps, no history recap, no pasted status files. Point at the one
  canonical context pack (e.g. a short `CLAUDE.md` / `AGENTS.md`) instead of
  re-deriving rules per spawn.
- Keep the coordinator's own context lean, because spawns may inherit it:
  delta-only reads (`git log --oneline -5`, tail of a status file, single
  queue rows via `grep`) rather than full re-reads.
- State facts the child cannot cheaply discover; omit anything it can read in
  one targeted command.

### 3. Reuse same-lane agents

Follow-up work in the same lane goes back to the **same child agent** — its
context is already paid for. A fresh spawn for a follow-up re-pays exploration
and risks contradicting decisions the first agent already made.

Reuse is not free forever: if an agent's context grows stale or it starts
re-litigating settled choices, retire it and start fresh with a slim brief
that records the settled choices (see `templates/HANDOFF.md`).

### 4. Cap reads and tool output

- Prefer `grep` / `head` / `tail` / line ranges over reading whole files,
  logs, or the full queue.
- Send build/benchmark output to a file; show only the tail (e.g. last
  20 lines) plus the exit code.
- Cap any single tool output at roughly **4k tokens**. If a command wants to
  print more, summarize, count, or sample first.
- Read a file once, note the facts you need, and refer to your notes. Re-reading
  the same file in the same session is almost always waste; if you must
  re-check, read only the changed range.

### 5. Cap parallelism

Default cap: **4 concurrent child agents** for work on one codebase.

More parallelism than that tends to duplicate exploration (four agents reading
the same files), create merge contention, and — for benchmarks — pollute
measurements through CPU contention, which forces re-runs and doubles cost.
Raise the cap only for genuinely independent, read-only, or
different-repository work, and lower it when tasks share files or a machine.

### 6. No re-verification loops

Once the agreed gate passes (CI green, acceptance met, benchmark recorded),
the task is done. Do not:

- re-run benchmarks to polish a report,
- re-verify a result a previous agent already verified under the same gate,
- wait indefinitely for a "quiet" machine — cap the wait, then record an
  honest no-run with the reason and move on.

Verification belongs at gates, designed once (see
[verification-gates.md](verification-gates.md)), not repeated ad hoc.

### 7. Compress reports

Child-agent final reports: **≤ ~300 words** — verdict, numbers with their
labels, commit/PR reference, blockers. Coordinator wave summary: **≤ ~10
lines**. Long reports tax every downstream reader, including future spawns
that inherit them.

### 8. Budget check per wave

Before and after each wave (a batch of parallel agents), record budget usage
for the current window — percent of a weekly cap, tokens, or dollars,
whichever your harness meters. Then compute **cost per completed task**.

- If a wave costs more than your threshold per task (starting example: more
  than ~1 percentage point of a weekly budget per completed task), shrink
  batch count or parallelism before the next wave and say why.
- Attribute usage per project/conversation where you can, over a fixed window
  (e.g. the current billing/reset week — never all-time, which hides current
  burn). A statusline-style one-liner works well:
  `weekly 37% used | project-a 59% | project-b 35% | system 4% | other 2%`.
- Keep usage reporting separate from task-status reporting, so neither
  interrupts the other; check stop-conditions internally and surface only the
  decision.
- Watch scheduled/recurring jobs especially: a cheap-looking job every
  15 minutes is ~672 runs a week and can quietly become the majority of
  usage. Give recurring jobs a cheap early-exit gate (e.g. "if the upstream
  commit SHA is unchanged, exit") and the longest interval that still serves
  the purpose.

### 9. No sleep/poll waiting loops

Waiting is a token cost, not just a time cost: every sleep-check or
process-poll cycle is a model iteration that re-reads context. In one
measured audit, waiting loops were 57% of all tool time (see
[agent-time-audit.md](agent-time-audit.md)).

- Local wait within the exec yield cap: one exec with the yield set
  at/above the expected duration; any check loop lives inside the shell
  (e.g. `scripts/wait_for.py`), not in the agent.
- Backgrounded or longer local work: rely on the completion handoff; do
  other work or end the turn. Never sleep-check or poll-loop it.
- External waits (CI, remote jobs): one long-yield exec if the
  coordinator must stay on it, otherwise a cheap script-hook detector
  that wakes the agent on completion (public data only — hooks usually
  have no credentials; mind unauthenticated rate limits).
- State this rule in every child brief and count violations in the
  post-wave audit like a budget breach; fresh agents otherwise
  rediscover sleep-checking.

### 10. Hard per-child budget cap

Batching (rule 1) needs a ceiling, or task size creep eats the saving:
in the same measured setup, child agents averaged ~2.7M raw input each
and the ~40% of agents over 2M raw accounted for ~65% of the week's
spend. Set a hard lifetime cap per child agent (example starting
point: ~2M raw input tokens — re-agree the number with your user and
your meter), enforced by:

- a **spawn gate**: never spawn/continue/reuse an agent predicted to
  exceed the cap — split into phases with written handoffs, shrink
  scope, or do it in the coordinator, before spawning;
- **in-brief stop conditions**: cap + closed scope in every brief; if
  scope grows beyond it, the agent stops, checkpoints, and hands back;
- **post-wave audit**: any agent over cap is a breach — log root cause,
  retire the agent, shrink the next wave; repeated breaches mean stop
  and re-plan. Most harnesses expose no runtime budget/kill switch, so
  gate + stop conditions + audit is the enforcement;
- exceptions only from the user, explicit, per spawn, recorded before
  spawning.

## Adapting the thresholds

The numbers above are starting points from one measured setup, not constants.
Adapt them with your own measurements:

1. **Measure your ratio.** For one representative run, record total input vs
   output, agents spawned, and tasks completed. If input:output is anywhere
   near two orders of magnitude, batching and slim briefs are your levers. If
   it's near 1:1, your bottleneck is elsewhere.
2. **Measure fixed cost per spawn.** Compare a trivial one-task agent's input
   against a batched agent's input per task. The difference is what batching
   saves; size batches so fixed cost is ≤ ~1/3 of per-task cost.
3. **Set the stop rule before starting.** Agree a budget ceiling for the run
   (percent of window, tokens, or money) and a checkpoint cadence, so
   "optimize, don't stop" vs "wind down now" is a decision made with numbers,
   not vibes.
4. **Re-tune after each wave.** Cost per completed task is the metric; if it
   rises, find which rule slipped (usually: fresh spawns for small tasks,
   whole-file reads, or parallelism creep) before raising the budget.

## Anti-patterns

- One agent per micro-task.
- Briefs that paste the board, the history, and the status file "for context".
- `cat`-ing whole source files, logs, or queues into context.
- Parallelism as a status symbol; benchmark runs competing for the same CPU.
- Re-running green checks for reassurance or report polish.
- Sleep-check / process-poll waiting loops (each cycle re-reads context).
- Uncapped child agents whose scope grows past their brief.
- Recurring jobs with no early-exit gate and no usage attribution.
- Reporting usage and task status in the same breath, in every chat.
- Dumping whole logs/queues instead of compressing tool output, and
  reading whole repos instead of querying a local index (see
  `connectors/lean-context/` — sqz compression measured -44–65% on
  log/git/JSON output; octocode small-model RAG for fuzzy questions,
  code graph for structure, grep for exact strings).
