#!/usr/bin/env python3
"""Deprecated shim: interleaved A/B benchmark, now bench_harness.py.

bench-harness 1.0.0 (scripts/bench_harness.py) supersedes this script:
same interleaving/paired-ratio/machine-label/hypotheses rules, plus
manifests, shapes, pins, identity gates, A/A control, host stamping and
parity bands. This file only re-exports the legacy API and CLI surface
(--config/--machine/--variant/...) from bench_harness so existing
callers keep working; new work should use bench_harness.py directly.
See docs/bench-harness.md for the migration note.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bench_harness import (  # noqa: E402,F401
    DEFAULT_REGEX,
    BenchError,
    RunError,
    build_result,
    check_hypotheses,
    format_table,
    normalize_variants,
    paired_ratios,
    parse_value,
    parse_variant_flag,
    run_bench,
    summarize,
    validate_machine,
)
from bench_harness import legacy_main as _legacy_main  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    return _legacy_main(argv, deprecated=True)


if __name__ == "__main__":
    raise SystemExit(main())
