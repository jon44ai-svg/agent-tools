# Benchmark — <what is being compared> (<YYYY-MM-DD>)

Copy-and-fill experiment record. The Hypotheses section is written
**before** the run and never edited afterwards; results go in
Hypotheses checked. A benchmark row is not done without the checked
section. See the `hypothesis-driven-experiments` and
`benchmark-comparison-truth` skills. Run it with
`scripts/bench_harness.py` (manifest template:
`templates/bench-manifest.example.json`; guide: `docs/bench-harness.md`)
so interleaving, A/A, identity and host labelling are enforced, and
attach the `bench-result/1` JSON as the raw record.

## Question

- Decision this settles: <ship / keep / drop / tune what, based on what>
- Sides: A = <candidate, exact version/commit> vs B = <pinned reference,
  exact version/commit + hash>
- Fixture: <model/input, quant/format, prompt, context depth — identical
  both sides>

## Hypotheses

Written before running. One row per hypothesis.

| # | Metric [machine, threads/config] | Expected range / pass line | Why (mechanism) | Kill result |
|---|---|---|---|---|
| H1 | <e.g. decode tok/s ratio A/B [VM, 1 thread]> | <e.g. 1.05–1.15×, pass ≥1.03×> | <why the effect should exist> | <e.g. <1.00× quiet paired> |
| H2 | <correctness/identity check> | <e.g. output hash identical> | <why it must hold> | <any mismatch> |

Pass lines derived from: <reference's own measured spread / prior runs /
requirement>. Comparison design: <interleaved paired runs, N pairs, one
quiet window, warmup discarded>.

## Method

- Commands (exact, runnable as written):
  ```
  <command for A>
  <command for B>
  ```
- Environment: <machine, CPU/RAM, OS, thread count, backend, cache
  precision, power/thermal state, known background load>
- Identity/correctness gate: <hash, exact-match, or tolerance check run
  before timing is trusted>

## Results

Paired runs, in run order. Quote paired ratios, not best-of.

| Pair | A [<label>] | B [<label>] | Ratio A/B | Notes (load, steal, thermals) |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

- Median A: <>  Median B: <>  Median paired ratio: <>
- Spread: <min–max or IQR, both sides>
- Identity check: <pass/fail, hash>
- Environment caveats: <steal/load/thermal/quota observations, or "quiet">

## Hypotheses checked

Never edit the Hypotheses section above; verdicts live here.

| # | Predicted | Measured | Verdict (held / failed / inconclusive) | What changes |
|---|---|---|---|---|
| H1 | | | | |
| H2 | | | | |

- Decision: <what ships / is dropped / is rerun, per the pass lines>
- Earlier claims retired: <any prior number this supersedes, or "none">
- Rerun needed: <what would settle an inconclusive verdict, or "none">
- Raw logs: <path/link to unedited output>
