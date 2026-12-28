# CodeGraph (local code intelligence)

[CodeGraph](https://github.com/colbymchenry/codegraph) (MIT) indexes a
codebase locally — symbols, callers/callees, impact — and answers
through its CLI and MCP tools, so agents query structure instead of
dumping files into context. This connector makes it a first-class,
allowed tool for Muse agents (and usable by general agents): no
credential, no network at runtime, telemetry forced off.

- Muse setup: copy this folder to
  `~/workspace/custom-connectors/custom.codegraph/` (or
  `python3 scripts/install.py --harness muse --connectors codegraph
  --apply` from an agent-tools clone). `connector.yaml` declares
  `require_auth: false` — there is no credential to register and no
  secure-connection flow to run.
- General setup: use `bin/codegraph.py` as-is from anywhere; it is
  stdlib-only and wraps whatever CodeGraph install it finds.

## Permission posture (what Muse should allow, and what it must not)

Allowed, no prompt needed after install:

- **Local execution**: `init`/`index`/`sync`/`status`/`query`/`callers`
  and the MCP server all run on your machine against your checkout.
  Indexing writes a `.codegraph/` directory in the target project —
  that is the only write surface.
- **No credential, no runtime network**: queries never leave the
  machine. If a run asks for network at query/index time, something is
  misconfigured — stop and check telemetry (below).

Install-time network only (approve these in Muse's prompt when they
appear; they are not needed again afterwards):

- `github.com` — cloning CodeGraph (and the Rattle fork branch below).
- `registry.npmjs.org` — only if you install dependencies with
  `npm ci` / `npm install`. A prebuilt install or an existing
  `node_modules` skips this entirely.
- The wasi-sdk download host — only if you rebuild a tree-sitter
  grammar wasm yourself (see
  [docs/codegraph-rattle.md](../../docs/codegraph-rattle.md)).

Never allow:

- **`telemetry.getcodegraph.com`** (or any CodeGraph telemetry host).
  CodeGraph collects anonymous usage stats by default and tries to POST
  them during indexing. Disable telemetry at install time, before first
  run: `codegraph telemetry off`, and run every invocation with
  `CODEGRAPH_TELEMETRY=0`. The helper in `bin/codegraph.py` forces that
  variable to `0` in the child environment, overriding whatever the
  caller set, so an agent cannot re-enable it by accident. If Muse
  prompts to allow the telemetry host, deny it — indexing and queries
  work fully without it (verified: a denied telemetry POST sent
  nothing and the index completed).

Verified in a Muse VM on 2026-12-28: the built CLI runs telemetry-off
with no approval prompt (`--help`/`status` exit 0), Rattle indexing and
`callers` queries complete locally, and the only durable network rule
the install needed was `github.com`. Treat that as an example to
re-check in your own Muse install, not a universal allowlist.

## Install

Upstream (all languages upstream supports):

```bash
git clone https://github.com/colbymchenry/codegraph
cd codegraph
npm ci            # Node 22; install-time network, see above
npm run build
CODEGRAPH_TELEMETRY=0 node dist/bin/codegraph.js telemetry off
export CODEGRAPH_DIST_JS="$PWD/dist/bin/codegraph.js"
```

Rattle (`.rt`) until
[colbymchenry/codegraph#3929](https://github.com/colbymchenry/codegraph/pull/3929)
merges: clone the fork branch instead —
`git clone --branch rattle-language https://github.com/jon44ai-svg/codegraph`
— then the same build. Pins, rebuild recipe, recall evidence, and gaps:
[docs/codegraph-rattle.md](../../docs/codegraph-rattle.md). Adding
another language: the
[codegraph-language-support](../../skills/codegraph-language-support/SKILL.md)
skill.

Inspect what you install before running it, and pin the commit you
reviewed; a language extractor runs over your whole codebase.

## Use

Always through the helper, so telemetry stays off mechanically:

```bash
python3 bin/codegraph.py init -y <project-dir>     # build the index
python3 bin/codegraph.py status <project-dir>      # languages, counts
python3 bin/codegraph.py query <symbol>            # find definitions
python3 bin/codegraph.py callers <symbol>          # who calls it
python3 bin/codegraph.py sync <project-dir>        # incremental update
```

Binary resolution: `$CODEGRAPH_BIN`, then `$CODEGRAPH_DIST_JS` (run via
`node`, override with `$CODEGRAPH_NODE`), then `~/.local/bin/codegraph`,
then `codegraph` on PATH. Missing binary exits 127 with the install
pointer; it never downloads anything itself.

For MCP use, register CodeGraph's own MCP server with your harness the
way upstream documents, with `CODEGRAPH_TELEMETRY=0` in its environment
— the same never-allow-telemetry rule applies to the server process.

## Rules that travel with this connector

- Telemetry off before first run, forced off by the helper thereafter;
  deny the telemetry host if prompted.
- Index copies or your own checkout deliberately: `init` writes
  `.codegraph/` into the target. Do not index a tree you must not
  modify — copy the files you need first.
- Extraction recall is not resolution parity: check for
  sibling-language-gated resolution paths before claiming a new
  language is fully supported (see the skill).
- No credentials are involved; if a future CodeGraph version asks for
  one, that is a new decision for your user, not a setup step to
  improvise.
