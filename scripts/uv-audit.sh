#!/bin/sh
# uv-audit.sh — audit Python packages for known vulnerabilities with uv.
#
# uv has no built-in `uv audit`; pip-audit (run ephemerally via uvx) is
# the standard path. It checks packages against the PyPI advisory DB.
#
# Usage:
#   sh uv-audit.sh                     # audit the current Python environment
#   sh uv-audit.sh 'requests==2.32.3' 'flask==3.0.3'
#                                      # audit pinned requirement specifiers
#   sh uv-audit.sh --tools             # also list uv tools + outdated check
#
# Pin versions (name==version) for reproducible results; unpinned names
# audit whatever resolves today. Exit code is pip-audit's: 0 = no known
# vulnerabilities, non-zero = findings or error. Needs network access to
# PyPI for the advisory database.
set -eu

usage() {
  echo "usage: sh uv-audit.sh [--tools] [requirement ...]"
  echo "  no requirements: audit the current Python environment"
  echo "  requirements:    pinned specifiers, e.g. 'requests==2.32.3'"
  echo "  --tools:         also list uv tools and check for outdated ones"
}

SHOW_TOOLS=0
REQS=""
for arg in "$@"; do
  case "$arg" in
    --help|-h) usage; exit 0 ;;
    --tools) SHOW_TOOLS=1 ;;
    *) REQS="$REQS
$arg" ;;
  esac
done

command -v uv >/dev/null 2>&1 || {
  echo "uv missing: install uv first (https://docs.astral.sh/uv/)" >&2
  exit 1
}
echo "== uv version =="
uv --version

if [ "$SHOW_TOOLS" = 1 ]; then
  echo "== installed uv tools =="
  uv tool list || true
  echo "== outdated tools (dry run) =="
  uv tool upgrade --all --dry-run || true
fi

echo "== pip-audit =="
if [ -n "$REQS" ]; then
  TMP_REQ=$(mktemp)
  trap 'rm -f "$TMP_REQ"' EXIT INT TERM
  printf '%s\n' "$REQS" | sed '/^$/d' > "$TMP_REQ"
  uvx pip-audit --desc on -r "$TMP_REQ"
else
  uvx pip-audit --desc on
fi
echo "audit clean"
