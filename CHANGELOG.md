# Changelog

All notable changes to this repo. Format loosely follows
[Keep a Changelog](https://keepachangelog.com); versions are dates until
the first tagged release. Add entries under **Unreleased** in the same
change that makes them.

## Unreleased

- **bench-harness 1.0.0**: `scripts/bench_harness.py` succeeds
  `bench_interleaved.py` (now a thin compatibility shim; its CLI/API
  keep working, translated onto the new core). Manifest in
  (`bench-manifest/1`), self-describing result out (`bench-result/1`
  with `harness_version`): interleaved rotated rounds, A/A control,
  paired ratios, identity gates before speed verdicts, host-CPU slug
  stamped into the machine label with cross-host/unknown-host refusal,
  pre-registered hypotheses enforced, host-scoped parity bands, and
  source/.text pin classes (exact/path-only/code-mismatch/…). Adapters
  are external-command parse presets (generic/tokps/ggml); guide in
  `docs/bench-harness.md`, manifest template in
  `templates/bench-manifest.example.json`, 28 harness tests ported and
  adapted (legacy compat covered by the unchanged bench_warm suite).

- `connectors/lean-context/connector.yaml`: Muse catalog entry
  (`require_auth: false`) — without it Muse connector search reports a
  catalog error for the installed connector.

- `connectors/codegraph/`: CodeGraph as a Muse-allowed local connector
  (`connector.yaml`, `require_auth: false`, no credential flow) with the
  permission posture written down — local execution allowed, install-time
  network only (github.com, npm registry), telemetry host never allowed —
  plus stdlib `bin/codegraph.py` helper that forces
  `CODEGRAPH_TELEMETRY=0` over any caller env, with tests. Connectors
  index now also lists lean-context.

- CodeGraph language support, shared as a worked solution:
  `skills/codegraph-language-support/` (23 skills total; measure the
  extension-remap baseline, pin grammar/wasm reproducibly, telemetry
  off, corpus recall, fork-Actions suite sharding),
  `docs/codegraph-rattle.md` (Rattle `.rt` pins, rebuild recipe,
  extractor semantics, 100% corpus recall evidence, upstream PR
  colbymchenry/codegraph#3929 status, known gaps), and
  `templates/codegraph-sharded-tests.yml`.

- Unverified layer, labelled as such: `docs/UNVERIFIED.md` index +
  per-item claim/evidence/verify recipes (APCA MCP routes, Colab narrow
  scopes, Termux on-device, large-file transfer, plugin packaging,
  MCP Registry `server.json` draft); multi-agent-coordination +
  hypothesis-driven-experiments skills (22 total), BENCHMARK template,
  interleaved bench harness + warm-path classifier (MCP 0.3.0, 11
  tools incl. catalog_search), estimate-calculator artifact, issue
  templates.
- `connectors/lean-context/`: sqz tool-output compression (-44% bench
  log, -65% git log, -47% JSONL measured 2026-12-28, byte-exact expand)
  + octocode local RAG in small-model config (bge-small-quantized,
  reranker off, offline pre-seeded cache; 3/3 fuzzy queries correct),
  stdlib `bin/lean.py` helper with tests, lean-context anti-pattern.
- Agent time audit + waiting rules: `docs/agent-time-audit.md` (audit
  method — dedupe by call id, root vs child stores, summed vs union
  time — plus measured findings and spiked wait strategies),
  lean-context rules 9 (no sleep/poll waiting loops) and 10 (hard
  per-child budget cap), matching parallel-waves skill bullets, and
  `scripts/wait_for.py` (stdlib condition waiter: file/cmd/shell/http,
  exit 0 met / 124 timeout) with tests.
- `connectors/google-colab/`: tunnel API + hosted MCP client with
  user-owned OAuth setup, scope minimization notes, google.com-domain
  boundary guidance, failure modes, and verified dead routes. Generic
  multi-part `scripts/termux/resume-download.zsh` (per-part md5 +
  assembled sha256 gates, error-page detection), `scripts/uv-audit.sh`,
  Termux Gradle-build + setup-changelog templates, offline WCAG
  contrast-checker artifact, mocked connector-logic tests.
- 11 more skills (20 total): benchmark-comparison-truth,
  ci-environment-parity, ephemeral-remote-compute,
  live-deploy-version-truth, long-job-heartbeat-checkpoint-logs,
  model-registry-engine-routing, repo-cloning, termux-on-device-work,
  termux-python-native-deps, testing-vitest-e2e-perf, ui-color-audit.
- `scripts/contrast.py` (WCAG 2.x; APCA deliberately not reimplemented —
  restrictive license, see NOTICE.md) and `secret_scan.py` patterns for
  Anthropic/Google/GitLab/npm/PyPI/JWT/URL-embedded credentials.
- MCP server 0.2.0: protocol-version negotiation, `instructions`,
  read-only annotations, `-32602` for unknown tools, `--help`/`--version`,
  and estimate_record/stats, kanban_next_id/check_refill, contrast_check
  tools (9 total).
- Fixed recursive `_authorize()` in both GitHub connector helpers
  (would have recursed on first live Muse use) + regression tests.
- Repo scaffolding: AGENTS.md / CLAUDE.md working agreement, SECURITY.md,
  NOTICE.md, pull-request template, thicker .gitignore.
- Claude Code packaging: `.claude-plugin/plugin.json`,
  `.claude-plugin/marketplace.json`, root `.mcp.json` (stdio MCP server).
- `scripts/build_catalog.py` generating `catalog.json` + `llms.txt`
  (deterministic, `--check` for staleness).
- `scripts/install.py`: dry-run-first installer for muse / claude-code /
  generic harnesses; never overwrites without `--force`.
- `scripts/validate_repo.py`: internal links, skill frontmatter, artifact
  offline check, catalog freshness, README skill counts. Wired into CI
  (least-privilege permissions, Python 3.10/3.12/3.13 matrix).
- `connectors/github-pat/bin/github_release.py`: create release + upload
  assets with read-back-before-retry and digest verification.
- Termux helpers: `scripts/termux/run-latest.zsh`, native-deps recipe
  doc + idempotent installer template.
- Docs: warm incremental builds, bug-inbox spec template, dated research
  snapshots (UI/UX agent tooling, Android LLM speedup), section indexes
  for docs/templates/scripts.

## 2026-12-28

- Initial public toolbox: agent skills, GitHub PAT + Git LFS connector
  templates, stdlib scripts (secret scan, Bayesian estimate, JSONL
  kanban), dependency-free MCP server, docs, templates, standalone
  classifier artifact, unittest suite + CI. MIT licensed.
