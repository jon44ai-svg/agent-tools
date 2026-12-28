# Agent time audit: where the hours actually go

How to audit where an agent system's time goes — tool calls vs model
generation vs waiting — and the wait strategies that follow from it.
Companion to [lean-context-mode.md](lean-context-mode.md), which covers
the token side of the same problem.

## The measured shape (one example, 2026-12-28)

A ~90-hour window of heavy multi-agent coding work, audited from the
harness's own execution records (9,870 unique tool calls):

- **31.4 agent-hours blocked in tool calls vs ~10.5 agent-hours of model
  generation.** Active time split roughly 75% tools / 25% model, at
  1–5 seconds per model iteration. Model speed was not the bottleneck.
- **57% of tool time (17.9h) was waiting loops**: shell `sleep`-check
  cycles (557 calls, 9.0h, average 58s — a tight 55–59s cluster) plus
  process-poll calls (665 calls, 8.9h, average 48s). One coordinator
  agent alone spent 6.25h in 400 sleep calls; child agents spent 8.6h
  polling background processes, ~4–5 polls per process.
- Real shell work (non-sleep exec) was 11.6h. Everything else —
  file read/write/edit, spawning, tool discovery, options, tracking —
  was 0.42h combined across 2,761 calls. Fast tools are negligible in
  time however numerous; optimizing them is pointless.
- One recurring sync job's API discovery call (list available actions,
  ~5s) ran on nearly every one of 349 runs: 0.44h of pure rediscovery.
- Wall-clock: at least one tool was running only 11.9h of the 90h
  window — summed agent-time / union wall-time ≈ 2.6× parallelism.
  Coordinators were mostly idle waiting for the user or for child
  handoffs; child agents ran ~96% utilized.
- Tool failures were 0.6% of outputs — not a time sink.

The generalizable lesson: **waiting is usually the biggest sink, and
every wait cycle also costs a model iteration that re-reads context** —
so the time sink and the token sink are the same sink. Your numbers
will differ; measure before borrowing these.

## How to audit your own harness

1. **Get call/output interval pairs** from whatever execution record
   your harness keeps (transcript store, event ledger, tracing). Tool
   duration = output-recorded minus call-recorded.
2. **Dedupe by call id.** Forked/child transcripts typically inherit
   copies of parent calls; in the example, 17.5k transcript rows were
   5.4k unique calls, and child transcripts held another 1,052 inherited
   parent calls. Counting rows instead of unique calls inflates
   everything and misattributes ownership. Attribute a call to the
   earliest-created agent holding it.
3. **Separate root/coordinator calls from child calls** if they live in
   different stores — in the example they did, and the child store held
   the majority of tool time. Auditing only the coordinator store would
   have missed it.
4. **Classify shell calls by content**, not just tool name: a
   `sleep`-containing exec is waiting, not work. Keyword flags
   (sleep / bench / git / CI) with overlaps noted beat a single-label
   taxonomy. Duration histograms expose the pattern: clusters at the
   yield cap (~10s), at sleep-55, and at poll timeouts.
5. **Estimate model time from gaps**: tool-output (or incoming
   message) to next tool call / assistant text, capping gaps (e.g.
   ≤180s) to exclude idle waiting for the user or handoffs. Report
   iterations and average gap alongside the total.
6. **Report both summed agent-time and union wall-time.** Summed
   double-counts parallelism (that's the point — it prices agent
   capacity); union says how much of the clock had anything running.
   Their ratio is your effective parallelism.
7. **Attribute by owner** (conversation / job / project) for both root
   and child agents, and by period. Concentration is usually extreme:
   in the example one project was ~86% of tool time and 90% of tool
   time fell after one run started.

Caveats to state in your audit: timestamp resolution of each store,
backgrounded commands (their post-yield runtime shows up under
whatever waited for them, not under the exec), and whether the audit
turn itself is included.

## Wait strategies, spiked

One simulated ~35–50s external wait per variant (2026-12-28); baseline
from the audit above, not re-burned:

| Variant | Tool calls | Model iterations | Agent blocked | Verdict |
|---|---:|---:|---:|---|
| Sleep-check loop (baseline) | 1 per check | 1 per check | whole wait | the problem |
| Poll loop (baseline) | 1 per poll | 1 per poll | whole wait | the problem |
| Single long-yield exec, check loop inside the shell | 1 | 1 | whole wait | works; zero wasted cycles |
| Background exec + one long-timeout poll | 2 | 2 | whole wait | redundant if completion is delivered automatically |
| Background exec + completion handoff, do other work | 1 | 1 (+1 handoff) | ~0 | best for local jobs |
| Script-hook detector (polls in bash, wakes agent on change) | 0 agent calls | 0 until wake | 0 | best for external waits; detector run ~0.1s |
| Cached API action discovery (file read) | 0 | 0 | ~0 | ~0.08s vs ~2–5s rediscovery |

Decision rule:

- **Local wait within your exec yield cap** (often ~120s): one exec
  with the yield set at/above the expected duration; put any check
  loop inside the shell (see `scripts/wait_for.py`), not in the agent.
- **Local wait beyond the cap, or anything backgrounded**: rely on the
  completion handoff. Do other work or end the turn. Never sleep-check
  or poll-loop it. A single long-timeout poll only when the result is
  needed in-turn and there is genuinely nothing else to do.
- **External wait (CI, remote job)**: one long-yield exec
  (e.g. `gh run watch`) if the coordinator must stay on it; otherwise
  a cheap script-hook detector that wakes the agent on completion,
  one-shot (`disable_after_run` or equivalent). Hooks typically have
  no credentials: public APIs and `git fetch` work, authenticated
  checks do not. Mind unauthenticated rate limits (GitHub public API:
  60 req/h/IP ⇒ poll every ≥2–3 minutes, one wait at a time).
- **Repeated API discovery** (list-actions / schema fetch before every
  run of a recurring job): cache it in a file with explicit
  invalidation — on schema/unknown-action error, on artifact/service
  rebuild, or after a max age (e.g. 7 days). If no bulk endpoint
  exists, batch independent calls as parallel calls in one model
  iteration instead of sequential iterations.

Projected effect at the example's volume: 1,222 wait cycles become one
iteration per wait episode — roughly 800–1,000 context re-reads
eliminated and coordinator blocked time near zero during waits.
External wall time (CI/benchmark duration) is unchanged: this buys
agent freedom and tokens, not faster CI.

## Codify it

A waiting rule only works if it is in the brief every child agent
receives and counted in post-wave audits like a budget breach —
otherwise each fresh agent rediscovers sleep-checking. See
[lean-context-mode.md](lean-context-mode.md) rule 9.
