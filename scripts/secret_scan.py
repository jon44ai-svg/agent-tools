#!/usr/bin/env python3
"""Scan files/directories for likely secrets. Stdlib only, no network.

Usage:
    python3 scripts/secret_scan.py [PATH ...]   # default: .

Prints ``path:line: pattern-name`` for each hit (never the secret value).
Exit 1 if any hit, 0 if clean, 2 on usage/IO error for an explicit path.
Skips .git and other VCS/vendor dirs, binary files, and this script itself.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

# Patterns are assembled so this file's own source does not match them.
_PEM = "-----BEGIN " + r"(?:[A-Z0-9 ]+ )?" + "PRIVATE KEY-----"
PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("github-token-classic", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("github-token-fine-grained", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("aws-access-key-id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("aws-secret-access-key", re.compile(
        r"(?i)aws_secret_access_key\s*[:=]\s*['\"]?[A-Za-z0-9/+=]{40}")),
    ("private-key-pem", re.compile(_PEM)),
    ("bearer-token", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{20,}")),
    ("hsurr-surrogate", re.compile(r"\bhsurr:[A-Za-z0-9._\-]{8,}")),
    ("generic-secret-assignment", re.compile(
        r"(?i)\b(?:api[_-]?key|apikey|password|passwd|secret|access[_-]?token)"
        r"\s*[:=]\s*['\"][^'\"\s]{8,}['\"]")),
    ("anthropic-api-key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}")),
    ("openai-style-key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("google-api-key", re.compile(
        r"\bAIza[0-9A-Za-z_\-]{35}(?![0-9A-Za-z_\-])")),
    ("gitlab-token", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}")),
    ("npm-token", re.compile(r"\bnpm_[A-Za-z0-9]{36}(?![A-Za-z0-9])")),
    ("pypi-token", re.compile(r"\bpypi-AgEI[A-Za-z0-9_\-]{20,}")),
    ("jwt", re.compile(
        r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"
        r"\.[A-Za-z0-9_\-]{10,}")),
    ("url-embedded-credentials", re.compile(
        r"\b[a-zA-Z][a-zA-Z0-9+.\-]*://[^\s/:@]+:[^\s/@]+@")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
]

SKIP_DIRS = {".git", ".hg", ".svn", "__pycache__", "node_modules",
             ".venv", "venv", ".tox", "dist", "build"}
# Obvious placeholders are not secrets.
PLACEHOLDER = re.compile(
    r"(?i)(example|placeholder|changeme|your[-_]|xxxx|<[^>]+>|\$\{|os\.environ|getenv)")


def is_binary(data: bytes) -> bool:
    """Heuristic: NUL byte in the first chunk means binary."""
    return b"\x00" in data[:8192]


def scan_file(path: Path) -> list[tuple[int, str]]:
    """Return [(line_number, pattern_name)] hits in one file."""
    try:
        data = path.read_bytes()
    except OSError:
        return []
    if is_binary(data):
        return []
    hits: list[tuple[int, str]] = []
    text = data.decode("utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, pattern in PATTERNS:
            match = pattern.search(line)
            if match and not PLACEHOLDER.search(line[match.start():]):
                hits.append((lineno, name))
    return hits


def iter_files(paths: list[Path]):
    """Yield files under paths, skipping VCS/vendor dirs and this script."""
    self_path = Path(__file__).resolve()
    for base in paths:
        if base.is_file():
            candidates = [base]
        elif base.is_dir():
            candidates = []
            for root, dirs, files in os.walk(base):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                candidates.extend(Path(root) / f for f in sorted(files))
        else:
            candidates = []
        for candidate in candidates:
            try:
                if candidate.resolve() == self_path:
                    continue
            except OSError:
                pass
            yield candidate


def scan_paths(paths: list[str]) -> list[dict]:
    """Scan paths; return [{'path','line','pattern'}] (no secret values)."""
    results: list[dict] = []
    for file_path in iter_files([Path(p) for p in paths]):
        for lineno, name in scan_file(file_path):
            results.append({"path": str(file_path), "line": lineno,
                            "pattern": name})
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan files/dirs for likely secrets (values never printed).")
    parser.add_argument("paths", nargs="*", default=["."],
                        help="files or directories to scan (default: .)")
    args = parser.parse_args(argv)
    missing = [p for p in args.paths if not Path(p).exists()]
    if missing:
        print(f"error: path not found: {', '.join(missing)}", file=sys.stderr)
        return 2
    hits = scan_paths(args.paths)
    for hit in hits:
        print(f"{hit['path']}:{hit['line']}: {hit['pattern']}")
    if hits:
        print(f"{len(hits)} potential secret(s) found", file=sys.stderr)
        return 1
    print("no secrets found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
