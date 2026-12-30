# Docs

Guides distilled from real agent work, generalized. Preference-shaped
rules are examples to re-agree with your own user. Research snapshots
under `research/` are dated — re-verify before relying on them.

## Guides

| Doc | What |
|---|---|
| [import-into-your-agent.md](import-into-your-agent.md) | How to adopt this toolbox in Muse, Claude Code, or another harness; the re-agree-preferences rule |
| [lean-context-mode.md](lean-context-mode.md) | Running many subagents/sessions without spending the budget re-reading context |
| [agent-time-audit.md](agent-time-audit.md) | Auditing where agent time goes (tools vs model vs waiting); wait strategies that don't burn iterations |
| [queue-and-kanban.md](queue-and-kanban.md) | Append-only JSONL task board shared through git: last line per id wins, claims, refill floor |
| [multi-agent-coordination.md](multi-agent-coordination.md) | Several agents on one board/repo: claim-first protocol, handoff packet checklist, relayed questions, wrap notes, board hygiene |
| [bench-harness.md](bench-harness.md) | bench-harness 1.0.0: interleaved A/B methodology enforced by the runner (A/A, identity, host labels, parity bands, pins), manifest/result schemas, bench_interleaved migration, vendoring |
| [verification-gates.md](verification-gates.md) | Pre-registered predictions, labelled benchmarks, verified downloads, "done" meaning verified on the real target |
| [UNVERIFIED.md](UNVERIFIED.md) | Index of unverified surfaces: claim, evidence, and the recipe that would verify each |
| [termux-python-native-deps.md](termux-python-native-deps.md) | Python native deps in Termux/Android: no PyPI Android wheels for torch/onnxruntime → Termux packages + uv `--system-site-packages` + `--no-deps` one-by-one, TUR wheels, stubs, failure table |
| [warm-incremental-builds.md](warm-incremental-builds.md) | Warm incremental builds on a phone/slow builder: persistent tree, changed-files-only sync, gated warm path, verify-from-log checklist |
| [codegraph-rattle.md](codegraph-rattle.md) | Worked solution: real Rattle (.rt) support for CodeGraph — remap-baseline measurement, grammar/wasm pins + rebuild recipe, extractor semantics, corpus recall evidence, sharded full-suite verification, known gaps |

## Research snapshots (dated, re-verify)

| Doc | Snapshot | What |
|---|---|---|
| [research/uiux-agent-tooling-2026-12.md](research/uiux-agent-tooling-2026-12.md) | 2026-12-26 | UI/UX skills, MCP servers, and plugins for an agent workflow: verification-first stack, ranked shortlist, skip list, custom-skill gaps |
| [research/android-llm-speedup.md](research/android-llm-speedup.md) | 2026-12-20 | Speeding up small LLMs on Dimensity 7050-class Android SoCs: ranked levers, engine comparison, GPU/NPU reality, experiment list |
