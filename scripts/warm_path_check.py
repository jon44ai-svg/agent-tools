#!/usr/bin/env python3
"""Classify a build log as warm / cold / unknown from cache markers.

UNVERIFIED HEURISTIC: marker wording varies by build tool and version
(Gradle-ish markers below plus generic cache phrases). Verify the marker
set against your own tool's logs before trusting a verdict; a "warm"
claim should still be checked against the log lines in `evidence`.
This exists because "the build was fast" is not proof the warm path was
taken — and a silent cold rebuild can invalidate timing comparisons.

Usage:
    python3 scripts/warm_path_check.py build.log
    some-build 2>&1 | python3 scripts/warm_path_check.py -
    cat build.log | python3 scripts/warm_path_check.py   # stdin

Output (JSON): {"verdict": "warm"|"cold"|"unknown",
                "markers": {category: count, ...},
                "evidence": [matching log lines, capped],
                "reason": "why this verdict"}
Exit 0 whenever classification ran (any verdict); 2 if input unreadable.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Category -> line pattern. Warm categories prove reuse; cold categories
# prove work was (re)done or caches/daemons started from scratch.
WARM_PATTERNS = {
    "up_to_date": re.compile(r"\bUP-TO-DATE\b"),
    "from_cache": re.compile(r"\bFROM-CACHE\b"),
    "cache_hit": re.compile(
        r"cache hit|restored from cache|using cached|"
        r"loaded from cache", re.IGNORECASE),
    "no_work": re.compile(
        r"\b0 executed\b|nothing to do|already built|"
        r"no work to do", re.IGNORECASE),
}
COLD_PATTERNS = {
    "cache_miss": re.compile(
        r"cache miss|not cached|no cache (entry|found)|"
        r"cache (is )?empty", re.IGNORECASE),
    "daemon_start": re.compile(
        r"starting a gradle daemon|daemon started|cold start|"
        r"starting daemon", re.IGNORECASE),
    "clean": re.compile(
        r"> Task :?clean\b|cleaning build|deleting build dir|"
        r"fresh build", re.IGNORECASE),
}
# A task line that actually executed (not UP-TO-DATE / FROM-CACHE /
# SKIPPED / NO-SOURCE). Gradle prints "> Task :name" then an outcome
# suffix on the same line for reused tasks.
TASK_LINE = re.compile(r"^\s*> Task \S+")
TASK_REUSED = re.compile(r"\b(UP-TO-DATE|FROM-CACHE|SKIPPED|NO-SOURCE)\b")
GENERIC_EXECUTED = re.compile(
    r"^\s*(Compiling|Building|Linking|Bundling)\b")
EVIDENCE_CAP = 20


def classify(text: str) -> dict:
    """Classify build-log text; pure function, no I/O."""
    markers: dict[str, int] = {}
    evidence: list[str] = []

    def note(category: str, line: str) -> None:
        markers[category] = markers.get(category, 0) + 1
        if len(evidence) < EVIDENCE_CAP and line not in evidence:
            evidence.append(line)

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        for category, pattern in {**WARM_PATTERNS,
                                  **COLD_PATTERNS}.items():
            if pattern.search(line):
                note(category, line)
        if TASK_LINE.search(line) and not TASK_REUSED.search(line):
            note("executed_tasks", line)
        elif GENERIC_EXECUTED.search(line):
            note("executed_tasks", line)

    warm = sum(markers.get(c, 0) for c in WARM_PATTERNS)
    executed = markers.get("executed_tasks", 0)
    cold_signals = sum(markers.get(c, 0) for c in COLD_PATTERNS)

    if warm == 0 and executed == 0 and cold_signals == 0:
        verdict, reason = "unknown", "no warm or cold markers found"
    elif warm > 0 and executed == 0:
        verdict = "warm"
        reason = f"{warm} reuse marker(s), no executed tasks"
    elif warm == 0:
        verdict = "cold"
        reason = (f"no reuse markers; {executed} executed task(s), "
                  f"{cold_signals} cold signal(s)")
    else:
        share = warm / (warm + executed)
        if share >= 0.75:
            verdict = "warm"
            reason = (f"mostly reused: {warm} reuse vs {executed} "
                      f"executed ({share:.0%} reuse)")
        elif share <= 0.25:
            verdict = "cold"
            reason = (f"mostly executed: {warm} reuse vs {executed} "
                      f"executed ({share:.0%} reuse)")
        else:
            verdict = "unknown"
            reason = (f"mixed: {warm} reuse vs {executed} executed "
                      f"({share:.0%} reuse); inspect evidence")
    return {"verdict": verdict, "markers": markers,
            "evidence": evidence, "reason": reason}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Classify a build log warm/cold/unknown from "
                    "cache markers (unverified heuristic; see module "
                    "docstring). Prints JSON.")
    parser.add_argument("path", nargs="?", default="-",
                        help="log file, or '-' / omitted for stdin")
    args = parser.parse_args(argv)
    try:
        text = sys.stdin.read() if args.path == "-" else \
            Path(args.path).read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(classify(text), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
