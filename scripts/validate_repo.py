#!/usr/bin/env python3
"""Validate this repo's internal consistency. Stdlib only, no network.

Checks:
  - internal Markdown links resolve (fenced code blocks ignored)
  - skill frontmatter: name present and equal to the folder, description
    present
  - artifacts/*.html contain no external URLs (offline single-file rule)
  - catalog.json / llms.txt are fresh (scripts/build_catalog.py --check)
  - README skill counts match the tree: "N agent skills" in README.md and
    the skills table rows in skills/README.md (checked when present)

Usage: python3 scripts/validate_repo.py [--root DIR]
Exit 1 with a findings list if anything fails.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path
from urllib.parse import unquote

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
EXTERNAL_RE = re.compile(r"https?://|(?<![\w:])//[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _strip_fences(text: str) -> str:
    return re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)


def check_links(root: Path) -> list[str]:
    findings = []
    for md in sorted(root.rglob("*.md")):
        if ".git" in md.parts:
            continue
        text = _strip_fences(md.read_text(encoding="utf-8", errors="replace"))
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = unquote(target.split("#", 1)[0])
            if not path_part:
                continue
            resolved = (md.parent / path_part).resolve()
            if not resolved.exists():
                rel = md.relative_to(root).as_posix()
                findings.append(f"{rel}: broken link -> {target}")
    return findings


def check_frontmatter(root: Path) -> list[str]:
    findings = []
    for skill_md in sorted(root.glob("skills/*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        rel = skill_md.relative_to(root).as_posix()
        if not text.startswith("---"):
            findings.append(f"{rel}: missing frontmatter")
            continue
        end = text.find("\n---", 3)
        block = text[3:end] if end != -1 else ""
        fields = {}
        for line in block.splitlines():
            match = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
            if match:
                fields[match.group(1)] = match.group(2).strip().strip('"').strip("'")
        if fields.get("name") != skill_md.parent.name:
            findings.append(
                f"{rel}: frontmatter name {fields.get('name')!r} != "
                f"folder {skill_md.parent.name!r}")
        if not fields.get("description"):
            findings.append(f"{rel}: missing description")
    return findings


def check_artifacts(root: Path) -> list[str]:
    findings = []
    base = root / "artifacts"
    if not base.is_dir():
        return findings
    for html in sorted(base.glob("*.html")):
        text = html.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            if EXTERNAL_RE.search(line):
                rel = html.relative_to(root).as_posix()
                findings.append(f"{rel}:{lineno}: external URL in artifact")
    return findings


def check_catalog(root: Path) -> list[str]:
    script = root / "scripts" / "build_catalog.py"
    if not script.is_file():
        return ["scripts/build_catalog.py: missing"]
    spec = importlib.util.spec_from_file_location("build_catalog", script)
    if spec is None or spec.loader is None:
        return ["scripts/build_catalog.py: cannot load"]
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return list(module.check(root))


def check_readme_counts(root: Path) -> list[str]:
    findings = []
    actual = len(list(root.glob("skills/*/SKILL.md")))
    readme = root / "README.md"
    if readme.is_file():
        match = re.search(r"(\d+)\s+agent skills",
                          readme.read_text(encoding="utf-8", errors="replace"))
        if match and int(match.group(1)) != actual:
            findings.append(
                f"README.md: says {match.group(1)} agent skills, "
                f"tree has {actual}")
    skills_readme = root / "skills" / "README.md"
    if skills_readme.is_file():
        rows = re.findall(r"^\| \[[^\]]+\]\([^)]+/SKILL\.md\)",
                          skills_readme.read_text(encoding="utf-8",
                                                  errors="replace"),
                          flags=re.M)
        if rows and len(rows) != actual:
            findings.append(
                f"skills/README.md: {len(rows)} skill table rows, "
                f"tree has {actual} skills")
    return findings


def validate(root: Path) -> list[str]:
    findings: list[str] = []
    for check in (check_links, check_frontmatter, check_artifacts,
                  check_catalog, check_readme_counts):
        findings.extend(check(root))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",
                        default=str(Path(__file__).resolve().parent.parent),
                        help="repo root (default: parent of scripts/)")
    args = parser.parse_args(argv)
    findings = validate(Path(args.root))
    if findings:
        print(f"{len(findings)} finding(s):")
        for finding in findings:
            print(f"- {finding}")
        return 1
    print("repo validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
