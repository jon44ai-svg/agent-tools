# Templates

Copy-and-fill templates. Copy the file into your project, replace the
placeholders, and keep the append-only/timestamp rules where stated —
they are the mechanism, not decoration.

| Template | What |
|---|---|
| [REQUIREMENTS.md](REQUIREMENTS.md) | Timestamped requirements log: the human's words, superseded never rewritten |
| [DECISIONS.md](DECISIONS.md) | Append-only decisions/dilemmas log with priors, supersede by new entry |
| [GRILL.md](GRILL.md) | Clarifying-questions format: numbered, bracketed defaults, one "yes" accepts all |
| [HANDOFF.md](HANDOFF.md) | Agent-to-agent handoff: facts and pointers so the receiver need not re-explore |
| [PR-BODY.md](PR-BODY.md) | Pull-request body: what/why, prediction vs actual, verification, remainder |
| [BENCHMARK.md](BENCHMARK.md) | Experiment record: pre-registered Hypotheses with pass lines, paired-run table, Hypotheses checked verdicts |
| [bench-manifest.example.json](bench-manifest.example.json) | bench-harness manifest: targets/pins/identity/shapes/parity band (see docs/bench-harness.md) |
| [bug-inbox.md](bug-inbox.md) | Spec for a human↔agent bug inbox: schema, agent actions with status/project/since filters, notify-with-retry; never publish the DB |
| [termux-idempotent-installer.zsh](termux-idempotent-installer.zsh) | Termux installer template: cache-check/retry/wake-lock/step headers, package lists as args/env (see docs/termux-python-native-deps.md) |
| [termux-gradle-build.sh](termux-gradle-build.sh) | Termux Gradle build skeleton: noexec refusal, wake-lock, single-build lock, heap env, warm-path markers, versioned APK name |
| [termux-setup-changelog.md](termux-setup-changelog.md) | Format for a Termux environment changelog (Python/uv, packages, env changes, verified-by) |
| [codegraph-sharded-tests.yml](codegraph-sharded-tests.yml) | Fork-only GitHub Actions workflow: full CodeGraph vitest suite sharded 8 ways (telemetry off) when upstream has no PR CI |
| [kanban-items.example.jsonl](kanban-items.example.jsonl) | Example append-only kanban items (last line per id wins) |
| [kanban-events.example.jsonl](kanban-events.example.jsonl) | Example append-only kanban events log |
