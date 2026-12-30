# bench-harness — interleaved A/B benchmarking with enforced honesty

`scripts/bench_harness.py` (bench-harness **1.0.0**, stdlib only) is the
successor to `bench_interleaved.py`. It exists because the failure mode
of agent-run benchmarks is rarely the timing loop — it is quoting a
ratio whose sides ran on different machines, whose reference silently
changed, or whose hypothesis was written after seeing the number. The
harness enforces the methodology instead of documenting it and hoping.

## Methodology (enforced, fail-don't-warn)

- **Interleaved round-robin**, rotated per round, warmup discarded —
  never all-A-then-all-B, so drift hits every side alike.
- **Paired per-round ratios** vs the baseline are the headline.
- **A/A control**: the baseline runs duplicated as its own variant. If
  its paired median deviates from 1.0 beyond `aa_tolerance`, verdicts
  are `inconclusive-aa` — size rounds from the A/A spread, don't tune
  the band to make a run pass.
- **Identity before speed**: per-target identity gates (an identity
  hash printed by the target, expected output, a one-off verify
  command) are checked every run; failure blocks the speed verdict
  while keeping the ratio visible.
- **Machine+host+thread label on every number**: the manifest declares
  place+threads (`"[VM t1]"`); the harness stamps the detected host CPU
  slug into the result label (`"[VM EPYC-9D64 t1]"`). A place label
  alone hides host changes — a VM can migrate to a different host CPU
  under one label and break parity in a genuinely quiet window.
  Cross-machine and cross-host comparisons are refused
  (`compare_results`), legacy results with no recorded host are
  `unknown-host` (never silently equal), a manifest `expect_host`
  mismatch refuses to run, and a host changing mid-run downgrades
  verdicts to `inconclusive-host-change`.
- **Pre-registered hypotheses**: the manifest must name a file with a
  `## Hypotheses` heading, checked before anything runs.
- **Promotion is a verdict, not an action**: thresholds produce
  `pass | below-gate | identity-fail | inconclusive-aa |
  inconclusive-host-change | info`; shipping stays a human call.
- **Parity bands**: register an expected paired ratio for a target pair
  (`parity_bands`: numerator, denominator, metric/shape, centre,
  tolerance, host, provenance). Host-scoped — on another host the
  verdict is `not-applicable-host`, never applied cross-host. Gated by
  identity and A/A like promotion verdicts.
- **Pin classes**: a full-binary sha256 can be build-path-dependent
  (an embedded absolute source path changes it without changing code),
  so pins may record `source_file` + `source_sha256` +
  `source_build_path` (canonical) + `bin_sha256_canonical` +
  `text_sha256` (ELF `.text` = code identity), with target `binary`
  naming the built file. Each arm is classified before running:
  `exact | path-only | code-mismatch | source-mismatch |
  missing-binary | unverifiable`. Code/source mismatch blocks
  verdicts; path-only does not.

## Manifest in, result out

One JSON manifest per experiment (`bench-manifest/1`); start from
[`templates/bench-manifest.example.json`](../templates/bench-manifest.example.json).
A target is an **external command plus a parse spec** — never an import
of the system under test. Adapters are parse presets:

| Adapter | Parses | Identity |
|---|---|---|
| `generic` | command + your `parse_regex` (last `(?P<value>...)` match) | optional `gen_sha_regex` |
| `tokps` | `tok/s:` / `t/s:` line | `gen_sha:` line (`rattle-engine` kept as an alias for pre-1.0 manifests) |
| `ggml` / `llama-bench` | llama-bench table row (`\| … \| 123.45 ± …`) | none |

Shapes are a grid (`{name, pp, tg, depth, threads, metric}`) with
`{pp} {tg} {depth} {threads} {shape} {ids} {metric}` command
placeholders plus manifest `vars` (`--var K=V` overrides; `K=@[json]`
splices a list). Pins record whatever reproduces the run: source
commit, model repo/revision/sha256, reference build, compiler pin.
Experiment-specific manifests and evidence stay in the consuming
project; only this generic core is shared.

The result (`bench-result/1`) embeds the full manifest, the harness
version, environment (host slug + raw CPU/OS/Python/timestamp),
per-shape raw per-round values, paired ratios, A/A, identity and
parity verdicts, and pin verification. A result file alone must be
enough to reproduce the run.

```bash
python3 scripts/bench_harness.py manifest.json --check        # validate only
python3 scripts/bench_harness.py manifest.json --out result.json
python3 scripts/bench_harness.py manifest.json --markdown     # PR table
python3 scripts/bench_harness.py --version                    # bench-harness 1.0.0
```

Exit 0 = every verdict pass/info (parity pass or not-applicable-host);
1 = run failure or non-pass verdict; 2 = manifest/rule error.
`--exit-on identity` exits 0 unless identity fails (verdicts still
reported) for workflows whose only hard gate is identity.

Explicit opt-outs exist for the legacy translation below and are
recorded in the embedded manifest when used: `aa_control: false`,
`rotate_rounds: false`, `allow_no_hypotheses: true`. Strict manifests
leave all three at their defaults.

## Migrating from bench_interleaved.py

`bench_interleaved.py` is now a thin shim re-exporting the legacy API
and CLI from `bench_harness.py` — one implementation, two front doors.
The legacy surface keeps working unchanged, including through
`bench_harness.py` itself:

```bash
python3 scripts/bench_harness.py --config bench.json          # variants form
python3 scripts/bench_harness.py --machine '[VM t1]' --rounds 5 \
    --hypotheses notes.md --variant 'base=./bench --old' \
    --variant 'new=./bench --new'
```

Legacy runs are translated to a manifest (A/A and rotation explicitly
off, so order and result shape are unchanged) and gain additive fields:
`machine_host_stamped`, `host`, `harness_version`, `schema`. Quote the
host-stamped label, not the declared one. To adopt the full harness,
rewrite the config as a manifest (variants → targets, add pins and
identity gates) — the numbers stay comparable because the core engine
is the same.

## Versioning and vendoring

bench-harness versions independently of this repo's changelog dates:
`VERSION` in `scripts/bench_harness.py`, stamped into every result as
`harness_version`, `--version` on the CLI. Schema changes bump
`bench-manifest/N` / `bench-result/N`; additive result fields do not.

Consumers whose CI must run offline from a checkout (no fetching this
repo at bench time) should **vendor the single file byte-identically**
and record the sync point next to it: version, source repo + path +
commit, and the file's sha256, with a test that fails when the vendored
copy drifts from its stamp. Updating = copy the new file, bump the
stamp, run the consumer's harness tests. Never edit a vendored copy in
place — fix upstream here and re-vendor, or the copies fork.

## Changelog

- **1.0.0** (2026-12-31): first published version. Manifest/result
  schemas, interleaving + rotation, A/A control, paired ratios,
  identity gates, host stamping/refusal, hypotheses/label enforcement,
  parity bands, source/.text pin classes, legacy bench_interleaved CLI
  translation. Generalized from a project harness that had already
  absorbed host-migration, parity-band and pin-class lessons in
  production use; project manifests/evidence stay with that project.
