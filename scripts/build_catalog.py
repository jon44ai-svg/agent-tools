#!/usr/bin/env python3
"""Generate catalog.json + llms.txt from the repo tree. Stdlib only.

Scans skills/*/SKILL.md frontmatter, connectors/*, scripts/*.py (plus
scripts/termux/*.zsh), docs/**/*.md, templates/*, artifacts/*, and the
MCP tool names declared in mcp/agent_tools_mcp.py (parsed as text, never
imported/executed). Output is deterministic: sorted by (kind, name, path),
no timestamps, so --check can diff byte-for-byte.

Usage:
    python3 scripts/build_catalog.py [--root DIR]           # write both files
    python3 scripts/build_catalog.py [--root DIR] --check   # exit 1 if stale
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

INSTALL = {
    "skill": "python3 scripts/install.py --harness muse|claude-code|generic "
             "--skills {name} --apply",
    "connector": "copy connectors/{name}/ to "
                 "~/workspace/custom-connectors/custom.{name}/ (Muse) and "
                 "register the credential via the secure connection flow; "
                 "see connectors/README.md",
    "script": "run from a clone: python3 scripts/{name}.py --help",
    "doc": "read in place; copy the rules you adopt into your agent's "
           "instructions and re-agree preference-shaped parts with your user",
    "template": "copy templates/{file} into your project and fill it in",
    "artifact": "open artifacts/{file} in a browser (single file, offline, "
                "no external requests)",
    "mcp-tool": "python3 mcp/agent_tools_mcp.py  # stdio MCP server; "
                "see mcp/README.md",
}


def _frontmatter(text: str) -> dict[str, str]:
    """Minimal YAML-frontmatter reader: top-level `key: value` lines only."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    fields: dict[str, str] = {}
    for line in text[3:end].splitlines():
        match = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if match:
            value = match.group(2).strip().strip('"').strip("'")
            fields[match.group(1)] = value
    return fields


def _first_paragraph(text: str) -> str:
    """First prose paragraph (wrapped lines joined), markdown stripped."""
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if lines:
                break
            continue
        if line.startswith(("#", "|", ">", "```", "<!--")):
            if lines:
                break
            continue
        if line.startswith("- "):
            if lines:
                break
            line = line[2:]
        lines.append(line)
    joined = " ".join(lines)
    joined = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", joined)
    return joined.replace("**", "").replace("`", "")


def _docstring_first_line(text: str) -> str:
    match = re.search(r'^\s*(?:#!/[^\n]*\n)?\s*"""(.*?)"""', text, re.S)
    if not match:
        match = re.search(r"^\s*(?:#!/[^\n]*\n)?\s*'''(.*?)'''", text, re.S)
    if not match:
        return ""
    for line in match.group(1).splitlines():
        if line.strip():
            return line.strip()
    return ""


def _shell_header(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") and not stripped.startswith("#!"):
            return stripped.lstrip("#").strip()
        if stripped and not stripped.startswith("#!"):
            break
    return ""


def _item(name: str, kind: str, path: str, description: str,
          file: str = "") -> dict:
    install = INSTALL[kind].format(name=name, file=file or Path(path).name)
    return {"name": name, "kind": kind, "path": path,
            "description": description, "install": install}


def scan_skills(root: Path) -> list[dict]:
    items = []
    for skill_md in sorted(root.glob("skills/*/SKILL.md")):
        fields = _frontmatter(skill_md.read_text(encoding="utf-8"))
        name = fields.get("name") or skill_md.parent.name
        items.append(_item(name, "skill",
                           skill_md.relative_to(root).as_posix(),
                           fields.get("description", "")))
    return items


def scan_connectors(root: Path) -> list[dict]:
    items = []
    base = root / "connectors"
    if not base.is_dir():
        return items
    for entry in sorted(base.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        description = ""
        doc = entry / "CONNECTOR.md"
        if doc.is_file():
            description = _first_paragraph(doc.read_text(encoding="utf-8"))
        items.append(_item(entry.name, "connector",
                           entry.relative_to(root).as_posix(), description))
    return items


def scan_scripts(root: Path) -> list[dict]:
    items = []
    for script in sorted(root.glob("scripts/*.py")):
        description = _docstring_first_line(
            script.read_text(encoding="utf-8"))
        items.append(_item(script.stem, "script",
                           script.relative_to(root).as_posix(), description))
    for script in sorted(root.glob("scripts/termux/*.zsh")):
        description = _shell_header(script.read_text(encoding="utf-8"))
        item = _item(script.stem, "script",
                     script.relative_to(root).as_posix(), description)
        item["install"] = f"copy to the device and run: zsh {script.name} --help"
        items.append(item)
    return items


def scan_docs(root: Path) -> list[dict]:
    items = []
    for doc in sorted(root.glob("docs/**/*.md")):
        if doc.name == "README.md":
            continue
        text = doc.read_text(encoding="utf-8")
        title = re.search(r"^#\s+(.+)$", text, re.M)
        name = doc.stem
        description = _first_paragraph(text)
        if title and description:
            description = f"{title.group(1).strip()} — {description}"
        elif title:
            description = title.group(1).strip()
        items.append(_item(name, "doc", doc.relative_to(root).as_posix(),
                           description))
    return items


def scan_templates(root: Path) -> list[dict]:
    items = []
    base = root / "templates"
    if not base.is_dir():
        return items
    for entry in sorted(base.iterdir()):
        if not entry.is_file() or entry.name == "README.md":
            continue
        description = ""
        if entry.suffix == ".md":
            description = _first_paragraph(entry.read_text(encoding="utf-8"))
        elif entry.suffix == ".zsh":
            description = _shell_header(entry.read_text(encoding="utf-8"))
        elif entry.suffix == ".jsonl":
            description = "Example JSONL data (see docs/queue-and-kanban.md)"
        items.append(_item(entry.stem, "template",
                           entry.relative_to(root).as_posix(), description,
                           file=entry.name))
    return items


def scan_artifacts(root: Path) -> list[dict]:
    items = []
    base = root / "artifacts"
    if not base.is_dir():
        return items
    for entry in sorted(base.iterdir()):
        if not entry.is_file() or entry.name == "README.md":
            continue
        text = entry.read_text(encoding="utf-8", errors="replace")
        title = re.search(r"<title>([^<]+)</title>", text, re.I)
        description = title.group(1).strip() if title else ""
        items.append(_item(entry.stem, "artifact",
                           entry.relative_to(root).as_posix(), description,
                           file=entry.name))
    return items


def scan_mcp_tools(root: Path) -> list[dict]:
    """Parse TOOLS names/descriptions from the MCP server source as text."""
    server = root / "mcp" / "agent_tools_mcp.py"
    if not server.is_file():
        return []
    text = server.read_text(encoding="utf-8")
    block_match = re.search(r"^TOOLS\s*=\s*\[(.*?)^\]", text, re.S | re.M)
    block = block_match.group(1) if block_match else text
    items = []
    # Dict form: {"name": "x", "description": "..." "..."}
    pattern = re.compile(
        r'"name":\s*"([^"]+)"\s*,\s*"description":\s*'
        r'((?:"(?:[^"\\]|\\.)*"\s*)+)')
    # Helper form: _tool("x", "..." "...", {...})
    helper = re.compile(
        r'_tool\(\s*"([^"]+)"\s*,\s*'
        r'((?:"(?:[^"\\]|\\.)*"\s*)+),')
    seen = set()
    for name, raw_desc in pattern.findall(block) + helper.findall(block):
        if name in seen:
            continue
        seen.add(name)
        parts = re.findall(r'"((?:[^"\\]|\\.)*)"', raw_desc)
        description = "".join(parts).replace('\\"', '"')
        items.append(_item(name, "mcp-tool", "mcp/agent_tools_mcp.py",
                           description))
    return items


def build_catalog(root: Path) -> dict:
    items: list[dict] = []
    for scanner in (scan_skills, scan_connectors, scan_scripts, scan_docs,
                    scan_templates, scan_artifacts, scan_mcp_tools):
        items.extend(scanner(root))
    items.sort(key=lambda i: (i["kind"], i["name"], i["path"]))
    return {"generated_by": "scripts/build_catalog.py", "items": items}


def render_catalog_json(catalog: dict) -> str:
    return json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"


def render_llms_txt(catalog: dict) -> str:
    lines = [
        "# agent-tools",
        "",
        "> Reusable tools for AI agents: skills, connector templates,",
        "> scripts, an MCP server, docs, templates, and standalone",
        "> artifacts. Generated by scripts/build_catalog.py from the repo",
        "> tree; catalog.json is the machine-readable twin. Preferences",
        "> encoded in these tools are examples to re-agree with your user.",
        "",
    ]
    kinds = ["skill", "connector", "script", "mcp-tool", "doc",
             "template", "artifact"]
    for kind in kinds:
        group = [i for i in catalog["items"] if i["kind"] == kind]
        if not group:
            continue
        lines.append(f"## {kind}s")
        lines.append("")
        for item in group:
            desc = f": {item['description']}" if item["description"] else ""
            lines.append(f"- [{item['name']}]({item['path']}){desc}")
            lines.append(f"  Install: {item['install']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def check(root: Path) -> list[str]:
    """Return stale-file findings (empty list means fresh)."""
    catalog = build_catalog(root)
    expected = {
        "catalog.json": render_catalog_json(catalog),
        "llms.txt": render_llms_txt(catalog),
    }
    findings = []
    for filename, wanted in expected.items():
        path = root / filename
        if not path.is_file():
            findings.append(f"{filename}: missing (run build_catalog.py)")
        elif path.read_text(encoding="utf-8") != wanted:
            findings.append(f"{filename}: stale (run build_catalog.py)")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent),
                        help="repo root (default: parent of scripts/)")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if catalog.json/llms.txt are stale")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if args.check:
        findings = check(root)
        for finding in findings:
            print(finding)
        if findings:
            return 1
        print("catalog.json and llms.txt are fresh")
        return 0
    catalog = build_catalog(root)
    (root / "catalog.json").write_text(render_catalog_json(catalog),
                                       encoding="utf-8")
    (root / "llms.txt").write_text(render_llms_txt(catalog),
                                   encoding="utf-8")
    print(f"wrote catalog.json + llms.txt ({len(catalog['items'])} items)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
