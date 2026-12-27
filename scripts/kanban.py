#!/usr/bin/env python3
"""JSONL kanban helper: last line per id wins. Stdlib only.

Each line is a JSON object with at least {"id": ..., "status": ...}.
Later lines for the same id supersede earlier ones (append-only board).
Blank lines are ignored.

Usage:
    python3 scripts/kanban.py count items.jsonl
    python3 scripts/kanban.py check-refill items.jsonl \\
        --threshold 10 --target 100
    python3 scripts/kanban.py next-id items.jsonl --prefix s

check-refill exits 0 when todo > threshold, 1 when a refill is due
(todo <= threshold), so it can gate scripts/hooks.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path


def load_items(path: str | Path) -> dict[str, dict]:
    """Return {id: item} with the last line per id winning."""
    items: dict[str, dict] = {}
    text = Path(path).read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{lineno}: invalid JSON: {exc}") from exc
        if not isinstance(row, dict) or "id" not in row:
            raise ValueError(f"{path}:{lineno}: row needs an 'id' field")
        items[str(row["id"])] = row
    return items


def count_by_status(items: dict[str, dict]) -> dict:
    counts = Counter(str(item.get("status", "unknown"))
                     for item in items.values())
    return {"total": len(items), "by_status": dict(sorted(counts.items()))}


def check_refill(items: dict[str, dict], threshold: int = 10,
                 target: int = 100, status: str = "todo") -> dict:
    """Refill is due when count of `status` items is <= threshold."""
    current = sum(1 for i in items.values() if i.get("status") == status)
    due = current <= threshold
    return {
        "status": status,
        "current": current,
        "threshold": threshold,
        "target": target,
        "refill_due": due,
        "needed": max(0, target - current) if due else 0,
        "message": (f"refill due: {current} {status} <= {threshold}; "
                    f"add {max(0, target - current)} to reach {target}"
                    if due else
                    f"ok: {current} {status} > {threshold}, no refill"),
    }


def next_id(items: dict[str, dict], prefix: str = "s") -> str:
    """Next free '<prefix><n>' id: max existing numeric suffix + 1."""
    pattern = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    highest = 0
    for item_id in items:
        match = pattern.match(item_id)
        if match:
            highest = max(highest, int(match.group(1)))
    return f"{prefix}{highest + 1}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    c = sub.add_parser("count", help="counts by status (last line wins)")
    c.add_argument("path", help="items.jsonl")

    r = sub.add_parser("check-refill",
                       help="exit 1 if todo <= threshold (refill due)")
    r.add_argument("path", help="items.jsonl")
    r.add_argument("--threshold", type=int, default=10)
    r.add_argument("--target", type=int, default=100)
    r.add_argument("--status", default="todo")

    n = sub.add_parser("next-id", help="next free id for a prefix")
    n.add_argument("path", help="items.jsonl")
    n.add_argument("--prefix", default="s")

    args = parser.parse_args(argv)
    try:
        items = load_items(args.path)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.command == "count":
        print(json.dumps(count_by_status(items), indent=2))
        return 0
    if args.command == "next-id":
        print(next_id(items, args.prefix))
        return 0
    result = check_refill(items, args.threshold, args.target, args.status)
    print(result["message"])
    return 1 if result["refill_due"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
