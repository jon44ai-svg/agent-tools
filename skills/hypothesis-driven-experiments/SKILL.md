---
name: hypothesis-driven-experiments
description: "Use before running any benchmark, experiment, spike, or A/B comparison whose result will decide something: pre-register hypotheses, then check them against measured results before marking the work done"
metadata:
  version: "1.0.0"
---

# Hypothesis-Driven Experiments

An experiment without a pre-registered expectation can rationalize any
outcome. Writing the hypothesis down before the run — with numbers —
turns the result into evidence: held, failed, or inconclusive, each of
which changes what you do next. This skill pairs with
`benchmark-comparison-truth` (how to measure fairly); this one is about
committing to a prediction before measuring.

## Before the run: ## Hypotheses

Write a `## Hypotheses` section in the experiment doc, board row, or PR
body before executing anything. Each hypothesis states:

- **Metric and label**: exactly what will be measured, on what machine,
  with what thread count / configuration (e.g. "decode tok/s [VM, 1
  thread]"). An unlabelled metric cannot be checked later because
  nobody can reproduce its conditions.
- **Expected range or pass line**: a number, not a direction. "Faster"
  is not a hypothesis; "1.05–1.15× the reference, pass at ≥1.03×" is.
  Derive the pass line from the reference's own measured spread where
  possible, so noise does not decide.
- **Why**: the mechanism you believe produces the effect. The why is
  what a failed hypothesis actually falsifies; without it, a miss
  teaches nothing.
- **What would change your mind**: the result that kills the approach,
  stated while killing it is still cheap.

Pre-register the comparison design too: interleaved/paired runs in one
quiet window, same inputs both sides, one pinned reference. Deciding
the design after seeing numbers is how flattering comparisons happen.

## After the run: ## Hypotheses checked

Add a `## Hypotheses checked` section — never edit the before-section
to match results. For each hypothesis:

- **Predicted vs measured**, side by side, with the same labels.
- **Verdict**: held / failed / inconclusive. Inconclusive is a real
  verdict (load, steal, thermal throttling, fixture too small) and
  names the rerun that would settle it.
- **What changes**: the decision, design, or next experiment that
  follows from the verdict. A checked section that changes nothing was
  decoration.

A failed hypothesis is a finding, not an embarrassment: it closes a
route with evidence, which is exactly what the next agent needs to not
re-walk it. Report failures in the same status slot and prominence as
successes; retire any earlier flattering claim explicitly.

## Rules that keep it honest

- The work item is not done without the checked section. "Ran the
  bench, numbers in the log" without predicted-vs-measured is an
  unfinished experiment, however good the numbers look.
- Never move the pass line after the run. If the line was wrong, say
  so in the checked section, set a new line, and rerun — the old line
  and old result stay on record.
- Caveat the measurement environment in the checked section: host
  steal, background load, thermal state, quota limits. A ratio measured
  under contention is a hypothesis about contention until rerun quiet.
- Quote paired/interleaved ratios, not best-of blocks. Best-of selects
  for luck; paired medians describe the typical case the decision
  depends on.
- One experiment, one primary metric. Secondary metrics are reported
  but do not rescue a failed primary after the fact; if a secondary
  metric becomes the interesting one, that is the next experiment's
  hypothesis.

## Template

Use `templates/BENCHMARK.md` in this repo: it carries the Hypotheses /
Hypotheses checked sections, machine+thread labelling, paired-run
table, and environment caveats in copy-and-fill form.

## Personalize (agree with the user)

How strict the gate is — every experiment vs only decision-grade ones,
who may waive a checked section, where hypotheses live (doc, board
row, PR body) — is a working agreement. Example: decision-grade
benchmarks always; quick exploratory spikes get a one-line prediction
in the board note. Re-agree per project; do not assume.
