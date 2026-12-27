# Verification gates

Practices that keep agent-produced work honest: predictions made before the
fact, benchmarks labelled so they can be trusted, downloads verified, merges
gated on green checks, and "done" meaning verified on the real target — not
merely plausible.

## 1. Pre-register predictions

Before starting a task, spike, or benchmark, write down:

- the **hypothesis** (what you expect and why),
- a **median estimate** and a range (e.g. p10–p90) for duration or effect size,
- the **go/no-go criteria** that will decide adoption.

Afterwards, log the actual, the variance ratio, a one-line explanation, and
one improvement action. Rules:

- Never fabricate a prior retroactively. If an estimate is written after the
  fact, label it retroactive and weight it less in calibration.
- Track a per-task-class calibration multiplier (actual ÷ estimate) and apply
  it to future estimates; update it as evidence accumulates (a simple
  Bayesian/lognormal update works well — the point is that the multiplier is
  computed from logged data, not remembered vibes). Expect raw agent estimates
  to be systematically off, often by a large factor, in one direction per
  class: measure yours.
- Quote estimates as ranges **with a clock finish time**, and say when
  mid-flight scope additions move the finish.
- A spike (a time-boxed experiment to decide between options) is only useful
  with pre-registered criteria. "We tried it and it felt fine" is not a
  criterion; "≥30 fps on the target device and no input latency regression"
  is. Record revisit triggers for rejected options: what evidence would
  change the decision.

## 2. Label every benchmark; never compare across machines

Every reported number carries its conditions: **[machine + threads]** at
minimum, plus build/config and dataset where relevant.

```
decode 84.2 tok/s [laptop-a, 1 thread]
decode 121.7 tok/s [ci-runner, 4 threads]
```

- **Never compare numbers across machines** (or across thread counts, power
  states, or builds) as if they were one series. A speedup claim requires
  same machine, same conditions, before/after.
- Report the comparison baseline the same way, measured the same way, in the
  same session where possible. Ratios against a baseline measured elsewhere
  are marketing, not evidence.
- Cap "quiet machine" waits. If conditions won't settle, record an honest
  no-run with the reason rather than a contaminated number or an endless wait.
- Parallel agents pollute benchmarks (CPU contention). Serialize benchmark
  runs or label them as contended; see the parallel cap in
  [lean-context-mode.md](lean-context-mode.md).
- Keep the benchmark harness in the repo and update it in the same change as
  the code it measures, so results stay reproducible by the next agent.

## 3. Hash-verify downloads

Anything downloaded that will be executed, linked, or trusted — compilers,
models, datasets, binaries, archives — gets verified against a published
SHA-256 (or stronger) before use:

```bash
sha256sum downloaded-file
# compare character-for-character with the publisher's checksum
```

- Record the expected hash, source URL, and version in the repo (docs or a
  lockfile) so the next agent verifies against the same value.
- A mismatch means stop: re-download from the canonical source; if it still
  mismatches, treat the artifact as untrusted and escalate. Never "try it
  anyway".
- Pin versions. "Latest" is not a version; an unpinned dependency makes every
  past benchmark and test result unreproducible.

## 4. Green-CI merge gate

The default gate for merging agent work:

> **All required checks green on the final head → merge → verify the result
> on main / the live target.**

- Label advisory checks as advisory. Never report a gate as green while a
  required check is still running, skipped, or failing.
- Advance approval is real approval: if the human agreed "merge automatically
  when CI is 100% green", merge without re-asking — and if a check is red,
  don't merge and don't ask for an exception without evidence.
- Verify after merge: fetch the live URL / check main's content. A green
  build job does not prove the deploy step ran or hosting was enabled.
- **Never weaken proofs, tests, or checks to make them pass.** Deleting a
  failing test, loosening an assertion, skipping a proof obligation, or
  widening a tolerance to get green is falsifying the gate. If a test is
  genuinely wrong, fix it in a separate, explicitly-labelled change with the
  reasoning recorded — never silently inside the change it was blocking.
- "Connected/armed" ≠ able to act. Before promising a timed or autonomous
  action (a scheduled send, an auto-merge, a deploy), verify the exact action
  end-to-end, or label it unverified with the fallback ready.

## 5. Real-device / real-target verification

CI green and desktop checks are not "done" for anything a human will touch,
install, or run on specific hardware.

- Test on the real target (the actual phone, browser, OS, or dataset) at the
  real size/flow; review screenshots at target dimensions for overlap,
  clipping, and overflow.
- State plainly what remains unverified on real hardware instead of implying
  emulator/headless results settle it. "Verified headless; on-device retest
  outstanding: flicker, input feel, export path" is an honest status.
- What the user *feels* (latency, flicker, a silent failure, an ugly control)
  outranks correctness work they cannot feel. Order fixes accordingly and say
  so.
- Every export/download/share path must report visible success (with path) or
  visible failure — never silence. Test the error path itself; that is where
  the user reaches for it.
- When several builds exist, say plainly which one to install/test and which
  to skip.

## 6. Evidence in the report

Status reports carry numbers tied to evidence: tests passing (count), CI
state, live URL checked, actual vs predicted minutes, benchmark labels.
Compressed, but checkable — a reader should be able to re-run or look up
every claim. If a claim is unverified, label it unverified in the same
sentence.

## Checklist (copy into a PR or task note)

- [ ] Prediction/hypothesis recorded before starting (or labelled retroactive)
- [ ] Benchmarks labelled [machine + threads]; no cross-machine comparisons
- [ ] Downloads hash-verified; versions pinned; hashes recorded
- [ ] Required CI checks green on final head; advisory checks labelled
- [ ] No tests/proofs weakened to pass
- [ ] Post-merge main/live result verified
- [ ] Real-target verification done, or outstanding items listed explicitly
- [ ] Actual vs estimate logged; calibration updated
