#!/usr/bin/env python3
"""Lean-context helper: sqz compression + octocode local RAG (small-model).

Spiked 2026-12-28 on real bench/git/kanban files:
sqz -44% bench log / -65% git log / -47% kanban JSON, byte-exact expand;
octocode bge-small-quantized offline, 3/3 fuzzy queries correct top hit.

Usage:
  lean.py compress            # stdin -> sqz compressed stdout
  lean.py expand <ref>        # recover original
  lean.py recall <terms...>   # BM25 over sqz-seen outputs
  lean.py index <dir>         # octocode index (offline, small model)
  lean.py search <dir> <query...>  # token-efficient text format
  lean.py stats <dir>
No network: octocode env points at the pre-seeded model cache; never
let it download models (proxy CA fails + approval spam). Reranker off.
"""
import os
import subprocess
import sys

CACHE = os.path.expanduser("~/.local/share/octocode/fastembed")
ENV = {
    **os.environ,
    "FASTEMBED_CACHE_DIR": CACHE,
    "HF_HOME": CACHE,
    "HF_HUB_OFFLINE": "1",
}
BIN = os.environ.get("LEAN_CONTEXT_BIN", os.path.expanduser("~/.local/bin"))


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, env=ENV).returncode


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "compress":
        return run([f"{BIN}/sqz", "compress", "--verify"])
    if cmd == "expand" and rest:
        return run([f"{BIN}/sqz", "expand", rest[0]])
    if cmd == "recall" and rest:
        return run([f"{BIN}/sqz", "recall", *rest])
    if cmd in ("index", "stats") and rest:
        return run([f"{BIN}/octocode", cmd], cwd=rest[0])
    if cmd == "search" and len(rest) >= 2:
        return run(
            [f"{BIN}/octocode", "search", "--format", "text", " ".join(rest[1:])],
            cwd=rest[0],
        )
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
