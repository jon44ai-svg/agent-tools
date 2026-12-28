# CodeGraph Rattle (.rt) support — the worked solution

How Rattle, a Rust-like verified-systems language (`.rt` files), got real
[CodeGraph](https://github.com/colbymchenry/codegraph) indexing instead of
an extension remap — pins, recipe, evidence, and the gaps that remain.
The reusable procedure is the
[codegraph-language-support](../skills/codegraph-language-support/SKILL.md)
skill; this doc is the concrete instance other agents can copy or audit.

Status as of 2026-12-28: upstream PR
[colbymchenry/codegraph#3929](https://github.com/colbymchenry/codegraph/pull/3929)
is **open, not draft, mergeable**, one commit
(`06f32ff8ac4700af6114fdcec829a7ae61d9f866`, 8 files, +960/−1) on fork
branch
[jon44ai-svg/codegraph `rattle-language`](https://github.com/jon44ai-svg/codegraph/tree/rattle-language),
based on upstream `0044a8f4e2c191deae9180f4737d53dbf4526eb1` (v1.6.7).
Until it merges, build from the fork branch (below). When it merges,
update this status line and name the first release containing it.

## Why not just remap `.rt` to Rust?

Measured first, on a 148-file / ~658k-line Rattle corpus (llm.rattle).
The `.rt` → `rust` extension remap extracted definitions but:

- mislabelled every `const` as kind `variable` (1,117 of them);
- dropped ~18% of `use` imports (521/634 kept; glob imports dropped);
- labelled every node language `rust`;
- could not read contracts, ghost items, or `asm fn` at all.

That measurement became the pass bar: the real extractor had to beat the
remap on constants and imports and match it elsewhere.

## Pins

| Component | Pin |
|---|---|
| CodeGraph base | colbymchenry/codegraph `0044a8f4e2c191deae9180f4737d53dbf4526eb1` (v1.6.7) |
| Solution commit | `06f32ff8ac4700af6114fdcec829a7ae61d9f866` on `jon44ai-svg/codegraph` branch `rattle-language` |
| Grammar | [IVRZ-da/tree-sitter-rattle](https://github.com/IVRZ-da/tree-sitter-rattle) `a28735bae1ce7c872dfdf1955f9fb46f7e5794b5` (v0.1.7, MIT, ABI/LANGUAGE_VERSION 15, `parser.c` + external `scanner.c`) |
| tree-sitter-cli | 0.26.7 exact |
| Wasm compiler | wasi-sdk 29.0 (LLVM 21.1.4), auto-downloaded by tree-sitter-cli 0.26.7 — `tree-sitter build --wasm` does not invoke emscripten even when it is on PATH |
| web-tree-sitter | 0.25.10 installed (package.json `^0.25.3`) |
| Vendored wasm | `src/extraction/wasm/tree-sitter-rattle.wasm`, 1,672,216 bytes, sha256 `b74ae51d35c5b2a5b6ae734c8b0fa664c90cb89fc2b6d91fb474ed267865c2ef`, deterministic rebuild verified (identical sha256 twice), external scanner compiled in |

Telemetry: off on every invocation, always —
`CODEGRAPH_TELEMETRY=0` in the environment of each CodeGraph command and
in CI `env:`, plus `codegraph telemetry off`. Indexing a codebase must
not phone home as a side effect. For Muse agents this is packaged as
the [codegraph connector](../connectors/codegraph/CONNECTOR.md):
`require_auth: false`, local execution allowed, install-time network
only, telemetry host never allowed, helper forces the env var off.

## Use it before upstream merges

```bash
git clone --branch rattle-language https://github.com/jon44ai-svg/codegraph
cd codegraph
npm ci            # Node 22 (22.12–<25)
npm run build     # tsc + copy-assets ships the rattle wasm to dist/
CODEGRAPH_TELEMETRY=0 node dist/bin/codegraph.js init -y <your-rattle-project>
CODEGRAPH_TELEMETRY=0 node dist/bin/codegraph.js status <your-rattle-project>
# status should report language=rattle for .rt files; then query/callers as usual
```

## Rebuild the grammar wasm from source

```bash
# 1. pinned tree-sitter-cli in a scratch dir (bun or npm; exact version matters)
mkdir -p toolchain/ts-cli && cd toolchain/ts-cli
printf '{"name":"ts-cli-scratch","private":true}\n' > package.json
bun add tree-sitter-cli@0.26.7        # or: npm install tree-sitter-cli@0.26.7
cd ../..

# 2. grammar at the pin; first build auto-downloads wasi-sdk
git clone https://github.com/IVRZ-da/tree-sitter-rattle
git -C tree-sitter-rattle checkout a28735bae1ce7c872dfdf1955f9fb46f7e5794b5
cd tree-sitter-rattle
../toolchain/ts-cli/node_modules/.bin/tree-sitter build --wasm
sha256sum tree-sitter-rattle.wasm     # expect b74ae51d…c2ef, 1,672,216 bytes

# 3. vendor into a CodeGraph checkout and health-check
cp tree-sitter-rattle.wasm <codegraph>/src/extraction/wasm/
cd <codegraph>
CODEGRAPH_TELEMETRY=0 node scripts/add-lang/check-grammar.mjs \
  src/extraction/wasm/tree-sitter-rattle.wasm <a-large-real-.rt-file>
```

Health check at build time: ABI 15, 20/20 clean parses of an 8,110-line
engine file alongside 29 companion grammars; 992KB / 325k-node parse in
873ms. Rebuild produced the identical sha256.

## What the change contains (8 files)

- `src/extraction/languages/rattle.ts` (new, 506 lines, adapted from
  `rust.ts`): `fn` / `asm fn` / `safe fn`, struct + fields, enum +
  variants, `const` as kind `constant` (`static mut` = variable), `use`
  imports (simple/glob/grouped/aliased/pub, never dropped), impl methods
  qualified `Type::method`, trait + signature methods, `mod` (inline and
  bodiless) as module, type alias, visibility and signatures.
- Opacity decisions, documented in-file and test-covered: contracts are
  opaque (`contract_clause` / `antt_block` / `prove!` mint no symbols or
  calls); top-level ghost items become variables with a `ghost`
  decorator; ghost struct fields mint no field.
- Wiring: `src/types.ts` (+1, `rattle` in LANGUAGES — the default
  include glob is derived, so `.rt` indexes with no explicit config),
  `src/extraction/grammars.ts` (+10: wasm file, `.rt` extension,
  vendored set, display name), `src/extraction/languages/index.ts` (+2).
- `src/extraction/wasm/tree-sitter-rattle.wasm` (vendored, pin above).
- `__tests__/rattle-extraction.test.ts` (new, 18 cases; separate file
  rather than editing the 14.6k-line shared extraction test — folding in
  is mechanical if upstream prefers).
- README language table/list + one CHANGELOG sentence, house format.

## Verification evidence

- Corpus recall vs regex ground truth, 148 `.rt` files indexed in 35.7s
  (30,166 nodes / 90,743 edges, language `rattle`): fn 14,526/14,526,
  struct 1,984/1,984, enum 246/246, const 1,117/1,117 as `constant`,
  imports 634/634 — all 100%, vs the remap baseline above.
  `callers sample_token` on the shipped engine finds its `main` callers.
  Unresolved refs 139,685, mostly stdlib/method calls; duplicate fork
  names are the ambiguity ceiling, same as under the remap.
- Tests: 18/18 new extraction tests; grammar-wasm-bytes + include-config
  + add-lang-check-grammar 26/26; typecheck clean.
- Full suite: upstream has no PR CI, and the 1,091-file suite takes
  hours on a small VM, so it ran sharded 8 ways in the fork's Actions
  (Node 22, telemetry off, `fail-fast: false`):
  [run 52273130065](https://github.com/jon44ai-svg/codegraph/actions/runs/52273130065),
  8/8 shards green. Targeted suite + base-vs-branch triage of 4
  local-only failures (they pass on both refs in Actions, so local
  environment flakes):
  [run 52263979952](https://github.com/jon44ai-svg/codegraph/actions/runs/52263979952).
  The reusable workflow is
  [templates/codegraph-sharded-tests.yml](../templates/codegraph-sharded-tests.yml);
  it lives on the fork's `main` only and is not part of the PR.

## Known gaps (flagged, not fixed)

- Several core/resolution paths are gated `language === 'rust'` and do
  not yet apply to rattle: type-annotation refs, per-leaf use-binding
  refs, resolver scope rules, function-as-value capture. Extraction is
  complete; cross-file resolution is weaker than Rust's.
- Add-lang corpus A/B skipped: no popular public Rattle repos to
  benchmark against; the corpus was llm.rattle.
- Grammar coverage claims pin an older upstream Rattle; re-measure
  against current openrattleorg/rattle before relying on them for new
  language features.
- Windows/macOS untested. `npm run gate` OOMs at its `cobol-comments`
  project in the build environment, reproduced with the rattle wasm
  removed — pre-existing/environment, not this change; the gate has not
  been run in Actions.
- No native kernel; the wasm path is the support, per add-lang.

## Attribution

CodeGraph is MIT (Copyright (c) 2026 Colby Mchenry); the extractor is
adapted from its `rust.ts`. tree-sitter-rattle is MIT (fork of
tree-sitter-rust, Copyright (c) 2017 Maxim Sokolov; Rattle fork
Copyright (c) 2026 Johannes Lettner / ivory.green), and its NOTICE records
that the Rattle language reference / AnTT grammar it drew ideas from are
Apache-2.0 (Copyright 2026 Anthropic PBC), with no Anthropic code copied.
This repo ships no CodeGraph or grammar code — only the recipe, pins,
and evidence above; the code itself lives in the PR/fork linked at top.
