#!/usr/bin/env python3
"""Interleaved A/B benchmark harness. Stdlib only.

Variants run round-robin (A B A B ...), never all-A-then-all-B, so slow
drift (thermals, load, cache state) hits every variant alike. Quote the
paired per-round ratios, not just the medians.

Config file (JSON):
    {
      "machine": "[VM t1]",
      "rounds": 5,
      "warmup": 1,
      "timeout": 60,
      "hypotheses": "bench-notes.md",
      "variants": [
        {"name": "base", "command": ["./bench", "--old"],
         "parse_regex": "tok/s: (?P<value>[0-9.]+)"},
        {"name": "new", "command": ["./bench", "--new"],
         "parse_regex": "tok/s: (?P<value>[0-9.]+)"}
      ]
    }
"machine" may also be spelled "label_machine". parse_regex must contain
a named group "value"; the last match in combined stdout+stderr wins.
Default regex: the last number on the output.

Or inline variants (command is shell-split, no shell is invoked):
    python3 scripts/bench_interleaved.py --machine '[VM t1]' \\
        --rounds 5 --hypotheses bench-notes.md \\
        --variant 'base=./bench --old' --variant 'new=./bench --new'

Rules enforced:
- A bracketed machine label is required (--machine or config). Numbers
  without machine+thread labels are not comparable; unlabelled runs are
  refused.
- Pre-registered hypotheses: pass --hypotheses FILE (must exist and
  contain a '## Hypotheses' heading) or explicitly --no-hypotheses.
  Config may set "hypotheses" instead of the flag.
- Warmup rounds run interleaved too and are discarded.

Output: human table, then JSON (per-variant median/min/max/values,
paired ratios vs the first variant per round, run order). Use
--json-only or --table-only to pick one. A ratio > 1 means the variant's
value is higher than baseline; whether higher is better depends on the
metric (throughput yes, latency no) — the harness does not guess.

Exit codes: 0 ok, 1 a variant run failed/timed out/unparseable,
2 usage/config/hypotheses/machine-label error.
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import statistics
import subprocess
import sys
from pathlib import Path

DEFAULT_REGEX = r"(?P<value>[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"


class BenchError(Exception):
    """Config/usage error (exit 2)."""


class RunError(Exception):
    """A variant run failed (exit 1)."""


def summarize(values: list[float]) -> dict:
    if not values:
        raise ValueError("no values to summarize")
    return {
        "n": len(values),
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
        "values": list(values),
    }


def paired_ratios(baseline: list[float], other: list[float]) -> dict:
    """Per-round other/baseline ratios; rounds are paired by index."""
    if len(baseline) != len(other) or not baseline:
        raise ValueError("paired series must be non-empty and equal length")
    if any(b == 0 for b in baseline):
        raise ValueError("baseline contains 0; ratios undefined")
    ratios = [o / b for b, o in zip(baseline, other)]
    return {
        "ratios": ratios,
        "median_ratio": statistics.median(ratios),
        "min_ratio": min(ratios),
        "max_ratio": max(ratios),
    }


def parse_value(output: str, pattern: str) -> float:
    matches = list(re.finditer(pattern, output))
    if not matches:
        raise RunError(f"parse_regex found no match in output: "
                       f"{output[-200:]!r}")
    try:
        return float(matches[-1].group("value"))
    except (IndexError, ValueError) as exc:
        raise RunError(f"parse_regex needs a numeric (?P<value>...) "
                       f"group: {exc}") from exc


def validate_machine(machine: str | None) -> str:
    if not machine or not re.fullmatch(r"\[.+\]", machine.strip()):
        raise BenchError(
            "a bracketed machine label is required, e.g. "
            "--machine '[VM t1]' or \"machine\": \"[VM t1]\" in config; "
            "unlabelled numbers are not comparable")
    return machine.strip()


def check_hypotheses(path: str | None, no_hypotheses: bool) -> str | None:
    if no_hypotheses:
        return None
    if not path:
        raise BenchError(
            "pre-register hypotheses: pass --hypotheses FILE containing "
            "a '## Hypotheses' heading, or --no-hypotheses to override "
            "explicitly")
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise BenchError(f"hypotheses file unreadable: {exc}") from exc
    if "## Hypotheses" not in text:
        raise BenchError(
            f"{path} has no '## Hypotheses' heading; write the "
            "pre-registered hypotheses before running")
    return path


def normalize_variants(raw: list) -> list[dict]:
    if not isinstance(raw, list) or len(raw) < 2:
        raise BenchError("need at least 2 variants to compare")
    variants, seen = [], set()
    for item in raw:
        if not isinstance(item, dict):
            raise BenchError(f"variant must be an object: {item!r}")
        name = str(item.get("name") or "").strip()
        command = item.get("command")
        if isinstance(command, str):
            command = shlex.split(command)
        if not name or name in seen:
            raise BenchError(f"variant names must be unique/non-empty: "
                             f"{name!r}")
        if not isinstance(command, list) or not command or \
                not all(isinstance(c, str) for c in command):
            raise BenchError(f"variant {name!r}: command must be a "
                             "non-empty list of strings")
        pattern = str(item.get("parse_regex") or DEFAULT_REGEX)
        try:
            compiled = re.compile(pattern)
        except re.error as exc:
            raise BenchError(f"variant {name!r}: bad parse_regex: {exc}")
        if "value" not in compiled.groupindex:
            raise BenchError(f"variant {name!r}: parse_regex needs a "
                             "(?P<value>...) named group")
        seen.add(name)
        variants.append({"name": name, "command": command,
                         "parse_regex": pattern})
    return variants


def parse_variant_flag(spec: str, default_regex: str) -> dict:
    name, sep, command = spec.partition("=")
    if not sep or not name.strip() or not command.strip():
        raise BenchError(f"--variant must be NAME=COMMAND, got {spec!r}")
    return {"name": name.strip(), "command": shlex.split(command),
            "parse_regex": default_regex}


def run_once(variant: dict, timeout: float) -> float:
    try:
        proc = subprocess.run(variant["command"], capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise RunError(f"{variant['name']}: timed out after "
                       f"{timeout}s") from exc
    except OSError as exc:
        raise RunError(f"{variant['name']}: cannot run "
                       f"{variant['command'][0]!r}: {exc}") from exc
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        raise RunError(f"{variant['name']}: exit {proc.returncode}: "
                       f"{output[-200:]!r}")
    return parse_value(output, variant["parse_regex"])


def run_bench(variants: list[dict], rounds: int, warmup: int,
              timeout: float, runner=run_once) -> dict:
    """Interleaved rounds; returns values per variant + run order."""
    values: dict[str, list[float]] = {v["name"]: [] for v in variants}
    order: list[str] = []
    for _ in range(warmup):
        for variant in variants:
            runner(variant, timeout)
    for _ in range(rounds):
        for variant in variants:
            values[variant["name"]].append(runner(variant, timeout))
            order.append(variant["name"])
    return {"values": values, "order": order}


def build_result(machine: str, variants: list[dict], rounds: int,
                 warmup: int, bench: dict,
                 hypotheses: str | None) -> dict:
    baseline = variants[0]["name"]
    per_variant = {}
    for variant in variants:
        entry = summarize(bench["values"][variant["name"]])
        if variant["name"] != baseline:
            entry["paired_vs_baseline"] = paired_ratios(
                bench["values"][baseline],
                bench["values"][variant["name"]])
        per_variant[variant["name"]] = entry
    return {
        "machine": machine,
        "baseline": baseline,
        "rounds": rounds,
        "warmup": warmup,
        "hypotheses": hypotheses,
        "order": bench["order"],
        "variants": per_variant,
    }


def format_table(result: dict) -> str:
    lines = [f"machine {result['machine']}  rounds {result['rounds']}  "
             f"warmup {result['warmup']}  baseline {result['baseline']}",
             f"{'variant':<20} {'median':>12} {'min':>12} {'max':>12}  "
             "paired median ratio vs baseline"]
    for name, entry in result["variants"].items():
        ratio = entry.get("paired_vs_baseline", {}).get("median_ratio")
        ratio_text = f"{ratio:.4f}x" if ratio is not None else "(baseline)"
        lines.append(f"{name:<20} {entry['median']:>12.4g} "
                     f"{entry['min']:>12.4g} {entry['max']:>12.4g}  "
                     f"{ratio_text}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Interleaved A/B benchmark harness (round-robin "
                    "variants, paired ratios, machine label + "
                    "pre-registered hypotheses enforced).")
    parser.add_argument("--config", help="JSON config file (see module "
                                         "docstring)")
    parser.add_argument("--machine",
                        help="bracketed machine label, e.g. '[VM t1]'")
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--warmup", type=int)
    parser.add_argument("--timeout", type=float,
                        help="per-run timeout seconds (default 60)")
    parser.add_argument("--variant", action="append", default=[],
                        metavar="NAME=COMMAND",
                        help="inline variant; repeat per variant")
    parser.add_argument("--parse-regex", default=DEFAULT_REGEX,
                        help="regex with (?P<value>...) for inline "
                             "variants (default: last number)")
    parser.add_argument("--hypotheses",
                        help="file containing a '## Hypotheses' heading")
    parser.add_argument("--no-hypotheses", action="store_true",
                        help="explicitly run without pre-registered "
                             "hypotheses")
    parser.add_argument("--json-only", action="store_true")
    parser.add_argument("--table-only", action="store_true")
    args = parser.parse_args(argv)

    try:
        config: dict = {}
        if args.config:
            try:
                config = json.loads(Path(args.config).read_text(
                    encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise BenchError(f"config unreadable: {exc}") from exc
            if not isinstance(config, dict):
                raise BenchError("config must be a JSON object")
        machine = validate_machine(
            args.machine or config.get("machine")
            or config.get("label_machine"))
        hypotheses = check_hypotheses(
            args.hypotheses or config.get("hypotheses"),
            args.no_hypotheses)
        rounds = args.rounds if args.rounds is not None \
            else int(config.get("rounds", 5))
        warmup = args.warmup if args.warmup is not None \
            else int(config.get("warmup", 1))
        timeout = args.timeout if args.timeout is not None \
            else float(config.get("timeout", 60))
        if rounds < 1 or warmup < 0 or timeout <= 0:
            raise BenchError("rounds >= 1, warmup >= 0, timeout > 0")
        raw = [parse_variant_flag(v, args.parse_regex)
               for v in args.variant] or config.get("variants") or []
        variants = normalize_variants(raw)
    except BenchError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        bench = run_bench(variants, rounds, warmup, timeout)
        result = build_result(machine, variants, rounds, warmup, bench,
                              hypotheses)
    except (RunError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if not args.json_only:
        print(format_table(result))
    if not args.table_only:
        if not args.json_only:
            print()
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
