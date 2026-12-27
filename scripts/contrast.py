#!/usr/bin/env python3
"""WCAG 2.x color-contrast checker. Stdlib only, no network.

Usage:
    python3 scripts/contrast.py FG BG [FG BG ...]
    python3 scripts/contrast.py --json pairs.json
    python3 scripts/contrast.py --level AAA --json-out '#000' '#fff'

Colors are hex: #rgb or #rrggbb, with or without the leading '#'.
--json reads a file holding a list of {"name"?, "fg", "bg"} objects
(a single object, or {"pairs": [...]}, also works) and may be combined
with FG BG argument pairs. Output is a human table, or JSON with
--json-out.

Each pair reports its contrast ratio and AA/AAA pass/fail for normal
and large text (large = at least 18pt, or 14pt bold). Thresholds:
AA normal 4.5, AA large 3.0, AAA normal 7.0, AAA large 4.5.

Exit 1 if any pair fails --level (default AA, i.e. AA normal text;
also AA-large, AAA, AAA-large), 0 if all pass, 2 on usage/IO error.

WCAG 2.x only. APCA (the WCAG 3 draft method) is deliberately not
reimplemented here: its constants/algorithm carry a restrictive
license, so use the official apca-w3 package if you need APCA Lc
values.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Minimum contrast ratio per conformance level.
THRESHOLDS = {
    "AA": 4.5,        # AA, normal text
    "AA-large": 3.0,  # AA, large text
    "AAA": 7.0,       # AAA, normal text
    "AAA-large": 4.5,  # AAA, large text
}
_LEVEL_KEYS = {
    "AA": "aa_normal",
    "AA-large": "aa_large",
    "AAA": "aaa_normal",
    "AAA-large": "aaa_large",
}
_HEX_RE = re.compile(r"#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})")


def parse_hex(color: str) -> tuple[int, int, int]:
    """Parse '#rgb'/'#rrggbb' ( '#' optional) into (r, g, b) 0-255.

    Raises ValueError on anything else (named colors, rgb(), alpha...).
    """
    if not isinstance(color, str) or not _HEX_RE.fullmatch(color.strip()):
        raise ValueError(f"invalid hex color: {color!r} "
                         "(want #rgb or #rrggbb)")
    digits = color.strip().lstrip("#").lower()
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))


def normalize_hex(color: str) -> str:
    """Canonical '#rrggbb' lowercase form of a hex color."""
    return "#%02x%02x%02x" % parse_hex(color)


def _linearize(channel: int) -> float:
    srgb = channel / 255
    if srgb <= 0.04045:
        return srgb / 12.92
    return ((srgb + 0.055) / 1.055) ** 2.4


def relative_luminance(color: str | tuple[int, int, int]) -> float:
    """WCAG relative luminance (0.0 black .. 1.0 white).

    Accepts a hex string or an (r, g, b) tuple of 0-255 ints.
    """
    rgb = parse_hex(color) if isinstance(color, str) else color
    if len(rgb) != 3 or any(not 0 <= c <= 255 for c in rgb):
        raise ValueError(f"invalid RGB color: {color!r}")
    r, g, b = (_linearize(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str | tuple[int, int, int],
                   bg: str | tuple[int, int, int]) -> float:
    """WCAG contrast ratio between two colors, 1.0 .. 21.0."""
    lum_fg, lum_bg = relative_luminance(fg), relative_luminance(bg)
    lighter, darker = max(lum_fg, lum_bg), min(lum_fg, lum_bg)
    return (lighter + 0.05) / (darker + 0.05)


def assess(fg: str, bg: str, name: str | None = None) -> dict:
    """Assess one fg/bg pair: ratio plus AA/AAA pass flags."""
    ratio = contrast_ratio(fg, bg)
    return {
        "name": name,
        "fg": normalize_hex(fg),
        "bg": normalize_hex(bg),
        "ratio": round(ratio, 4),
        "aa_normal": ratio >= THRESHOLDS["AA"],
        "aa_large": ratio >= THRESHOLDS["AA-large"],
        "aaa_normal": ratio >= THRESHOLDS["AAA"],
        "aaa_large": ratio >= THRESHOLDS["AAA-large"],
    }


def normalize_level(level: str) -> str:
    """Canonical level name ('aa-large' -> 'AA-large'); ValueError if bad."""
    if isinstance(level, str):
        for known in THRESHOLDS:
            if level.strip().lower() == known.lower():
                return known
    raise ValueError(f"invalid level: {level!r} "
                     f"(want one of {', '.join(THRESHOLDS)})")


def passes_level(result: dict, level: str) -> bool:
    """True if an assess() result passes the given conformance level."""
    return bool(result[_LEVEL_KEYS[normalize_level(level)]])


def load_pairs_json(path: str) -> list[dict]:
    """Load {"name"?, "fg", "bg"} pairs from a JSON file.

    Accepts a list of pair objects, a single pair object, or
    {"pairs": [...]}. Raises ValueError/OSError on bad input.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "pairs" in data:
        data = data["pairs"]
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise ValueError(f"{path}: want a list of "
                         '{"name"?, "fg", "bg"} objects')
    pairs = []
    for i, row in enumerate(data):
        if not isinstance(row, dict) or "fg" not in row or "bg" not in row:
            raise ValueError(f"{path}: pair {i} needs 'fg' and 'bg'")
        name = row.get("name")
        pairs.append({"name": str(name) if name is not None else None,
                      "fg": str(row["fg"]), "bg": str(row["bg"])})
    return pairs


def _format_table(results: list[dict], level: str) -> str:
    def flag(ok: bool) -> str:
        return "pass" if ok else "FAIL"

    names = [r["name"] or f"{r['fg']} on {r['bg']}" for r in results]
    width = max(len(n) for n in names)
    lines = [f"{'pair':<{width}}  {'fg':<7}  {'bg':<7}  {'ratio':>6}  "
             f"{'AA':<4}  {'AA-lg':<5}  {'AAA':<4}  {'AAA-lg':<6}  "
             f"{level}"]
    for name, r in zip(names, results):
        lines.append(
            f"{name:<{width}}  {r['fg']:<7}  {r['bg']:<7}  "
            f"{r['ratio']:>5.2f}:1  {flag(r['aa_normal']):<4}  "
            f"{flag(r['aa_large']):<5}  {flag(r['aaa_normal']):<4}  "
            f"{flag(r['aaa_large']):<6}  "
            f"{'pass' if r['passes_level'] else 'FAIL'}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="WCAG 2.x contrast checker for hex color pairs.")
    parser.add_argument("colors", nargs="*", metavar="COLOR",
                        help="FG BG pairs, repeatable "
                             "(#rgb/#rrggbb, '#' optional)")
    parser.add_argument("--json", metavar="FILE",
                        help='JSON file of {"name"?, "fg", "bg"} pairs')
    parser.add_argument("--json-out", action="store_true",
                        help="print JSON instead of the human table")
    parser.add_argument("--level", default="AA",
                        help="level every pair must pass for exit 0: "
                             "AA (default, normal text), AA-large, "
                             "AAA, or AAA-large")
    args = parser.parse_args(argv)

    if len(args.colors) % 2:
        parser.error("colors must come in FG BG pairs")
    pairs = [{"name": None, "fg": args.colors[i], "bg": args.colors[i + 1]}
             for i in range(0, len(args.colors), 2)]
    try:
        level = normalize_level(args.level)
        if args.json:
            pairs += load_pairs_json(args.json)
        if not pairs:
            parser.error("no pairs: pass FG BG arguments and/or --json FILE")
        results = []
        for pair in pairs:
            result = assess(pair["fg"], pair["bg"], pair["name"])
            result["passes_level"] = passes_level(result, level)
            results.append(result)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    all_pass = all(r["passes_level"] for r in results)
    if args.json_out:
        print(json.dumps({"level": level, "all_pass": all_pass,
                          "pairs": results}, indent=2))
    else:
        print(_format_table(results, level))
        failed = sum(1 for r in results if not r["passes_level"])
        print(f"{len(results) - failed}/{len(results)} pair(s) pass {level}",
              file=sys.stderr)
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
