#!/usr/bin/env python3
"""CodeGraph helper: run the local CodeGraph CLI with telemetry forced off.

CodeGraph is local-only once installed: indexing and queries need no
network and no credential. Its one phone-home surface is usage
telemetry, so this wrapper overrides CODEGRAPH_TELEMETRY to "0" in the
child environment no matter what the caller set — disable telemetry at
install time, before first run, and keep it disabled mechanically.

Usage:
  codegraph.py <codegraph args...>   # e.g. init -y <dir>, status <dir>,
                                     # query <symbol>, callers <symbol>

Binary resolution order:
  $CODEGRAPH_BIN        path to a codegraph executable
  $CODEGRAPH_DIST_JS    path to dist/bin/codegraph.js (run via node)
  ~/.local/bin/codegraph
  codegraph on PATH
"""
import os
import shutil
import subprocess
import sys


def child_env(env=None):
    """Caller environment with telemetry forced off (never inherited on)."""
    merged = dict(os.environ if env is None else env)
    merged["CODEGRAPH_TELEMETRY"] = "0"
    return merged


def resolve_command(env=None):
    """Return the argv prefix that runs CodeGraph, or None if not found."""
    env = os.environ if env is None else env
    binary = env.get("CODEGRAPH_BIN")
    if binary:
        return [binary]
    dist_js = env.get("CODEGRAPH_DIST_JS")
    if dist_js:
        return [env.get("CODEGRAPH_NODE", "node"), dist_js]
    local = os.path.expanduser("~/.local/bin/codegraph")
    if os.path.isfile(local) and os.access(local, os.X_OK):
        return [local]
    on_path = shutil.which("codegraph", path=env.get("PATH"))
    if on_path:
        return [on_path]
    return None


def main(argv, env=None):
    if not argv:
        print(__doc__)
        return 2
    command = resolve_command(env)
    if command is None:
        print(
            "codegraph not found: install it (see CONNECTOR.md) or set "
            "CODEGRAPH_BIN / CODEGRAPH_DIST_JS",
            file=sys.stderr,
        )
        return 127
    try:
        return subprocess.run(
            command + list(argv), env=child_env(env)
        ).returncode
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
