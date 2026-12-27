#!/usr/bin/env python3
"""Install skills/connectors from this repo into an agent harness.

Dry-run by default: prints the exact copies it would make. Pass --apply to
copy. Existing destinations are never overwritten without --force.

Harnesses:
  muse        skills -> <dest>/custom-skills/<name>/
              connectors -> <dest>/custom-connectors/custom.<name>/
              (default dest: ~/workspace)
  claude-code skills -> <dest>/.claude/skills/<name>/
              (default dest: current directory; connectors are Muse-only
              and are skipped with a note)
  generic     no copies; prints paste instructions per skill

Examples:
    python3 scripts/install.py --harness muse --skills all
    python3 scripts/install.py --harness muse --skills plan-grill-defaults --apply
    python3 scripts/install.py --harness claude-code --skills all --dest ~/myproj --apply
    python3 scripts/install.py --harness generic --skills all
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def available(root: Path, kind: str) -> list[str]:
    base = root / kind
    if kind == "skills":
        return sorted(p.parent.name for p in base.glob("*/SKILL.md"))
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.iterdir()
                  if p.is_dir() and not p.name.startswith("."))


def select(requested: str, names: list[str], label: str) -> list[str]:
    if requested == "all":
        return list(names)
    if requested == "none":
        return []
    wanted = [part.strip() for part in requested.split(",") if part.strip()]
    unknown = [name for name in wanted if name not in names]
    if unknown:
        raise SystemExit(
            f"unknown {label}: {', '.join(unknown)}\n"
            f"available: {', '.join(names) or '(none)'}")
    return wanted


def plan(root: Path, harness: str, skills: list[str],
         connectors: list[str], dest: Path) -> list[tuple[Path, Path]]:
    """Return [(source_dir, destination_dir)] copies for the harness."""
    copies: list[tuple[Path, Path]] = []
    if harness == "muse":
        for name in skills:
            copies.append((root / "skills" / name,
                           dest / "custom-skills" / name))
        for name in connectors:
            copies.append((root / "connectors" / name,
                           dest / "custom-connectors" / f"custom.{name}"))
    elif harness == "claude-code":
        for name in skills:
            copies.append((root / "skills" / name,
                           dest / ".claude" / "skills" / name))
    return copies


def generic_instructions(root: Path, skills: list[str]) -> list[str]:
    lines = ["Generic harness: no files copied. For each skill below, paste",
             "the body of SKILL.md (below the frontmatter) into your agent's",
             "system prompt / instructions file, or point the agent at the",
             "file and tell it to follow the skill when the frontmatter",
             "description matches the task. Re-agree preference-shaped rules",
             "with your user before treating them as standing instructions.",
             ""]
    for name in skills:
        lines.append(f"- {name}: {(root / 'skills' / name / 'SKILL.md')}")
    return lines


def run(root: Path, harness: str, skills_arg: str, connectors_arg: str,
        dest: Path, apply: bool, force: bool) -> int:
    skills = select(skills_arg, available(root, "skills"), "skills")
    connectors = select(connectors_arg, available(root, "connectors"),
                        "connectors")
    if harness == "generic":
        print("\n".join(generic_instructions(root, skills)))
        return 0
    if harness == "claude-code" and connectors:
        print("note: connectors are Muse templates; skipping "
              f"{', '.join(connectors)} for claude-code")
        connectors = []
    copies = plan(root, harness, skills, connectors, dest)
    if not copies:
        print("nothing selected")
        return 0
    conflicts = 0
    for source, target in copies:
        exists = target.exists()
        if exists and not force:
            conflicts += 1
            verb = "SKIP (exists, use --force to overwrite)" if apply \
                else "WOULD SKIP (exists, use --force to overwrite)"
            print(f"{verb}: {source} -> {target}")
            continue
        if not apply:
            print(f"WOULD COPY: {source} -> {target}")
            continue
        if exists:  # --force: replace the planned destination only
            if target.is_dir() and not target.is_symlink():
                shutil.rmtree(target)
            else:
                target.unlink()
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, target,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        print(f"COPIED: {source} -> {target}")
    if not apply:
        print("dry-run only; re-run with --apply to copy")
    if conflicts:
        print(f"{conflicts} destination(s) already exist and were not "
              "overwritten")
        return 1 if apply else 0  # dry-run plan itself succeeded
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness", required=True,
                        choices=["muse", "claude-code", "generic"])
    parser.add_argument("--skills", default="all",
                        help="'all', 'none', or comma-separated skill names")
    parser.add_argument("--connectors", default="all",
                        help="'all', 'none', or comma-separated names "
                             "(muse harness only)")
    parser.add_argument("--dest", default=None,
                        help="base directory override (muse default "
                             "~/workspace, claude-code default '.')")
    parser.add_argument("--root", default=str(REPO_ROOT),
                        help="repo root (default: parent of scripts/)")
    parser.add_argument("--apply", action="store_true",
                        help="actually copy (default: dry-run)")
    parser.add_argument("--force", action="store_true",
                        help="overwrite existing destinations")
    args = parser.parse_args(argv)
    if args.dest:
        dest = Path(args.dest).expanduser()
    elif args.harness == "muse":
        dest = Path.home() / "workspace"
    else:
        dest = Path.cwd()
    return run(Path(args.root), args.harness, args.skills, args.connectors,
               dest, args.apply, args.force)


if __name__ == "__main__":
    raise SystemExit(main())
