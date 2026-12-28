# lean-context (sqz + octocode)

Two local tools that keep agent context small instead of dumping files
and logs into the model. Spiked 2026-12-28 on real files; numbers below
are that spike's measurements, re-verify on your own corpus.

## sqz — compress tool output

[sqz](https://github.com/ojuschugh1/sqz) (Rust, Apache-2.0, zero
telemetry, offline, deterministic). Pinned **2.2.0**: prebuilt
`sqz-v2.2.0-x86_64-unknown-linux-musl.tar.gz` from GitHub releases
(6,328,530 B, sha256 `2b05ca3027f42312bc8f2addd9cc99468512a3a9c229e885e13e362c3546a7fe`)
into `~/.local/bin/sqz`, or `uv tool install sqz==2.2.0`.

Measured first-pass reductions (`sqz compress --verify`):
bench log **-44%** tokens, `git log --stat` **-65%**, JSONL queue
**-47%**; source code passes through unchanged by design. Repeat
content collapses to a short ref token; `sqz expand <ref>` recovers the
original byte-exact. `sqz recall <terms>` BM25-searches everything it
has compressed.

Rule: log/JSON/git/test output goes through compression; raw multi-KB
dumps into context are a defect. Where the harness has no tool-output
hook, pipe explicitly in the command/brief.

## octocode — local semantic RAG

[octocode](https://github.com/Muvon/octocode) (Rust CLI/MCP,
Apache-2.0): symbol-aware chunking, hybrid vector+BM25 search, live
symbol graph. Use for fuzzy "where is X handled" over code+docs;
structure questions belong to a code graph, exact strings to grep.

**Small-model config is the trick.** Defaults (jina code + nomic text
embeddings + reranker) are heavy: in the spike they indexed 9/94 files
in 100s on a small VM and model downloads failed behind a TLS-intercepting
proxy. With both embedding models set to
`fastembed:BAAI/bge-small-en-v1.5-quantized`, reranker off, and
`embeddings_batch_size = 64`, the same repo indexed 94 files/665 blocks
(~9 min on that VM) and 3/3 fuzzy queries returned the correct top hit
(~2.3s/query including model load). Octocode's own docs recommend
smaller local models for slow indexing.

Setup notes:
- Pre-seed the model cache (`~/.local/share/octocode/fastembed`) with a
  tool that respects your proxy CA (e.g. `huggingface_hub`
  snapshot_download with `SSL_CERT_FILE` set), then run offline:
  `FASTEMBED_CACHE_DIR` + `HF_HOME` pointing at the cache,
  `HF_HUB_OFFLINE=1`. Never let bulk model downloads run unattended —
  parallel downloads can spam approval prompts in sandboxed harnesses.
- Search with `--format text` (token-efficient) or MCP; default CLI
  output is verbose.
- Index once per repo and reuse; re-index incrementally.

## Helper

`bin/lean.py` (stdlib only) wraps both with the offline env baked in:

```bash
python3 connectors/lean-context/bin/lean.py compress < big.log
python3 connectors/lean-context/bin/lean.py expand <ref>
python3 connectors/lean-context/bin/lean.py recall <terms...>
python3 connectors/lean-context/bin/lean.py index <repo-dir>
python3 connectors/lean-context/bin/lean.py search <repo-dir> <query...>
python3 connectors/lean-context/bin/lean.py stats <repo-dir>
```

Binaries are looked up in `$LEAN_CONTEXT_BIN` (default `~/.local/bin`).
No credentials, no network at runtime.
