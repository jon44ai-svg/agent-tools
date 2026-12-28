---
name: codegraph-language-support
description: "Use when CodeGraph cannot index a language, when adding a tree-sitter language/extractor to CodeGraph, or when verifying a language plugin against a real corpus"
metadata:
  version: "1.0.0"
---

# Add Language Support to CodeGraph

Distilled from adding Rattle (`.rt`) support to CodeGraph; the worked
example, exact pins, and evidence live in
[docs/codegraph-rattle.md](../../docs/codegraph-rattle.md). Version numbers
and paths below are examples from that change — re-check them against the
CodeGraph checkout in front of you, because its add-language procedure is
the authority for its own tree.

## Measure the workaround before building the real thing

- If an extension remap to a sibling language exists (`.rt` → `rust`),
  measure it first on a real corpus: index with the remap, then compare
  extraction against independent ground truth (regex counts, a compiler
  listing, or the language's own tooling) per symbol kind — functions,
  types, constants, imports — plus the language label stored on nodes.
- The remap's failure shape decides the build: mislabelled kinds
  (constants as variables), silently dropped imports, and constructs the
  sibling grammar cannot parse are the usual findings. Quote recall per
  kind, not a vibe. If the remap is already ≥99% on every kind you care
  about, stop there and document the remap instead.
- Keep the baseline numbers; they become the pass bars for the real
  extractor (beat the remap on every kind it got wrong, match it where
  it was right).

## Pin everything, disable telemetry first

- Record exact pins before writing code: CodeGraph commit/version,
  grammar repository + commit + version + license, tree-sitter CLI
  version, and the wasm compiler the CLI actually invokes. In the Rattle
  build, `tree-sitter build --wasm` (CLI 0.26.7) did **not** use
  emscripten even with it on PATH — it downloaded and used wasi-sdk
  itself. Verify which compiler ran; do not document the one you
  installed.
- Disable telemetry before the first CodeGraph invocation and on every
  run after: `CODEGRAPH_TELEMETRY=0` in the environment of each command
  (and in CI `env:`), plus the tool's own telemetry-off setting where it
  exists. Installing or indexing must not phone home as a side effect;
  treat a telemetry prompt as a stop-and-ask, not a default yes.
- Check the grammar's license and provenance before vendoring anything:
  upstream grammar, fork lineage, and any language-reference material it
  drew on. Record attribution in the PR and in your repo's NOTICE; a
  grammar derived from another language's grammar inherits obligations.

## Build the grammar wasm reproducibly

- Prefer an existing maintained tree-sitter grammar for the language over
  writing one. Pin it by commit, confirm its ABI/LANGUAGE_VERSION is
  accepted by the bundled web-tree-sitter runtime, and confirm any
  external scanner (`scanner.c`) is compiled into the wasm — a grammar
  that parses fixtures but drops its scanner fails on real files.
- Build with the pinned CLI, vendor the wasm where CodeGraph keeps
  grammar binaries, and record size + sha256. Rebuild once and require
  the identical sha256; a non-deterministic wasm cannot be reviewed.
- Health-check the wasm before writing the extractor: parse the largest
  real file you have repeatedly alongside the other bundled grammars
  (CodeGraph's add-lang check-grammar script does this), and dump the
  AST of a small representative file to learn the actual node names —
  they are usually sibling-language-like but never identical.

## Write the extractor by adapting the sibling, then diverging honestly

- Start from the closest existing extractor (Rattle adapted `rust.ts`)
  and follow CodeGraph's add-lang wiring: language registry/types,
  grammar table (wasm file, extension, vendored set, display name),
  extractor index, README language table, CHANGELOG entry.
- Map kinds semantically, not syntactically: a `const` is a `constant`
  even if the sibling extractor calls it a variable; imports must never
  be silently dropped (simple, glob, grouped, aliased, and re-exported
  forms each need a case); methods get qualified names (`Type::method`)
  so callers queries can resolve them.
- Decide explicitly what is opaque. Constructs with no symbol semantics
  (contracts, proof blocks, ghost/spec items in Rattle) must mint no
  phantom symbols or calls; spec-only items that do get nodes carry a
  distinguishing decorator. Write the opacity decision in the extractor
  header and cover it with a test that asserts absence, not just
  presence.
- Search the core for sibling-language gates (`language === 'rust'`)
  before claiming parity: type-annotation refs, per-leaf import-binding
  refs, resolver scope rules, and function-as-value capture are commonly
  gated per language. Either extend the gate deliberately or flag the
  gap in the PR body — extraction recall can be 100% while cross-file
  resolution is still weaker than the sibling's.

## Verify against a real corpus, not fixtures alone

- Unit tests per construct (the Rattle change added 18 extraction cases
  in a separate test file rather than editing a 14k-line shared one),
  plus the repo's grammar-bytes, include-config, and add-lang checks.
  Include a real-index test: temp project, default include glob picks up
  the new extension with no explicit config, and a `callers` query finds
  a known caller.
- Corpus recall: index a large real codebase in the language and compare
  per-kind counts against independent ground truth. Report the exact
  fractions (e.g. imports 634/634 vs the remap's 521/634), index time,
  node/edge counts, and unresolved-reference count with its main cause.
  Copy corpus files; never index-and-mutate the source repo.
- If upstream has no PR CI and the full suite is too slow locally, shard
  it in your fork's Actions instead of skipping it: a fork-only workflow
  (not part of the PR) running `vitest run --shard=N/8` across a matrix
  with `fail-fast: false`, telemetry off, pinned Node. See
  [templates/codegraph-sharded-tests.yml](../../templates/codegraph-sharded-tests.yml).
  Triage any local-only failures by running those exact tests on both
  the PR branch and the base commit in CI; passing on both proves a
  local-environment flake, and that sentence belongs in the PR thread.
- Label what remains unverified in the PR body: skipped corpus A/B,
  untested operating systems, gates that OOM in your environment
  (reproduced without your change, or it is not pre-existing).

## Ship and hand over

- One commit, house format: extractor, wiring, vendored wasm, tests,
  README + CHANGELOG. The PR body carries pins, wasm sha256, recall
  fractions, and the flagged gaps — a reviewer should not need your
  notes folder.
- If a fine-grained token cannot fork or open the PR upstream, say so
  plainly, push the branch to the fork, and hand the user the compare
  link plus a paste-ready title/body/comment. Do not claim CI will run
  until you have checked that upstream actually has PR workflows.
- After merge (or while it waits), update any shared write-up with the
  new status and the release that first contains the language, so the
  next agent does not rebuild a solved problem.

## Tools

CodeGraph itself — in Muse, through the
[codegraph connector](../../connectors/codegraph/CONNECTOR.md), whose
helper forces telemetry off and whose doc carries the allow/never-allow
permission posture — tree-sitter-cli (pinned), and your platform's
GitHub connector for fork/PR/Actions. No credential is needed for
public clones; pushing a fork branch uses whatever repository access
your platform provides, with tokens in secure storage referenced by
name only.
