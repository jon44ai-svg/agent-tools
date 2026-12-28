#!/usr/bin/env python3
"""Dependency-free MCP server (stdio, JSON-RPC 2.0, stdlib only).

Run from the repo root:
    python3 mcp/agent_tools_mcp.py
    python3 mcp/agent_tools_mcp.py --help     # usage, exits immediately
    python3 mcp/agent_tools_mcp.py --version

Tools: secret_scan, estimate_predict, estimate_record, estimate_stats,
kanban_count, kanban_next_id, kanban_check_refill, contrast_check,
warm_path_check, catalog_search, grill_template. Logic is imported from ../scripts/ so CLI and MCP
never drift. See mcp/README.md for client configuration snippets.

This is a local stdio server: it runs with the launching client's
privileges, and every path argument is resolved relative to the
server process's working directory (not the repo, not the client).
Only estimate_record writes (it appends to its history file); all
other tools are read-only (see their readOnlyHint annotations).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
SERVER_VERSION = "0.3.0"
# Protocol versions this server speaks, oldest first. On initialize we
# reply with the client's version when supported, else the latest we
# support, per the MCP version-negotiation spec.
SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18")
LATEST_PROTOCOL_VERSION = SUPPORTED_PROTOCOL_VERSIONS[-1]
INSTRUCTIONS = (
    "Local stdio tools from the agent-tools repo. Path arguments are "
    "resolved relative to this server process's working directory. "
    "secret_scan reports path:line + pattern name and never returns "
    "secret values. estimate_record is the only writing tool (it "
    "appends to its history JSON file); every other tool is read-only. "
    "contrast_check implements WCAG 2.x ratios only (no APCA)."
)


def _load(name: str) -> ModuleType:
    """Import a sibling script from ../scripts/ by file path."""
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


secret_scan = _load("secret_scan")
estimate = _load("estimate")
kanban = _load("kanban")
contrast = _load("contrast")
warm_path_check = _load("warm_path_check")


def _tool(name: str, description: str, properties: dict,
          required: list[str] | None = None,
          read_only: bool = True) -> dict:
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return {
        "name": name,
        "description": description,
        "inputSchema": schema,
        "annotations": {"readOnlyHint": read_only},
    }


_HISTORY_PATH = {"type": "string",
                 "description": "History JSON path (default "
                                "'history.json', relative to the "
                                "server's working directory)"}
_KANBAN_PATH = {"type": "string",
                "description": "items.jsonl path (relative to the "
                               "server's working directory)"}

TOOLS = [
    _tool(
        "secret_scan",
        "Scan files/dirs for likely secrets. Returns path:line + "
        "pattern name, never secret values.",
        {"paths": {"type": "array", "items": {"type": "string"},
                   "description": "Files or dirs (default ['.'], "
                                  "relative to the server's cwd)"}},
    ),
    _tool(
        "estimate_predict",
        "Bayesian lognormal duration estimate: adjusted median + "
        "80% interval from per-class history.",
        {"median": {"type": "number",
                    "description": "Raw median estimate"},
         "class": {"type": "string", "description": "Task class"},
         "history_path": _HISTORY_PATH},
        required=["median", "class"],
    ),
    _tool(
        "estimate_record",
        "Record an actual duration into the history JSON file "
        "(creates/appends; this tool writes). Returns the entry.",
        {"class": {"type": "string", "description": "Task class"},
         "predicted": {"type": "number",
                       "description": "Predicted duration"},
         "actual": {"type": "number", "description": "Actual duration"},
         "history_path": _HISTORY_PATH},
        required=["class", "predicted", "actual"],
        read_only=False,
    ),
    _tool(
        "estimate_stats",
        "Per-class calibration summary of the estimate history.",
        {"history_path": _HISTORY_PATH},
    ),
    _tool(
        "kanban_count",
        "Count JSONL kanban items by status (last line per id wins).",
        {"path": _KANBAN_PATH},
        required=["path"],
    ),
    _tool(
        "kanban_next_id",
        "Next free '<prefix><n>' id on a JSONL kanban board.",
        {"path": _KANBAN_PATH,
         "prefix": {"type": "string",
                    "description": "Id prefix (default 's')"}},
        required=["path"],
    ),
    _tool(
        "kanban_check_refill",
        "Check whether a JSONL kanban queue needs refilling "
        "(due when count of status <= threshold).",
        {"path": _KANBAN_PATH,
         "threshold": {"type": "integer",
                       "description": "Refill at or below (default 10)"},
         "target": {"type": "integer",
                    "description": "Queue size to refill to "
                                   "(default 100)"},
         "status": {"type": "string",
                    "description": "Status to count (default 'todo')"}},
        required=["path"],
    ),
    _tool(
        "contrast_check",
        "WCAG 2.x contrast check for hex color pairs: ratio plus "
        "AA/AAA pass for normal and large text. Pass 'pairs' "
        "([{name?, fg, bg}]) or a single fg/bg. Colors are #rgb or "
        "#rrggbb, '#' optional.",
        {"pairs": {"type": "array",
                   "items": {"type": "object",
                             "properties": {
                                 "name": {"type": "string"},
                                 "fg": {"type": "string"},
                                 "bg": {"type": "string"}},
                             "required": ["fg", "bg"]}},
         "fg": {"type": "string", "description": "Single-pair foreground"},
         "bg": {"type": "string", "description": "Single-pair background"},
         "name": {"type": "string",
                  "description": "Single-pair label"},
         "level": {"type": "string",
                   "enum": ["AA", "AA-large", "AAA", "AAA-large"],
                   "description": "Level all pairs must pass for "
                                  "all_pass (default 'AA')"}},
    ),
    _tool(
        "warm_path_check",
        "Classify build-log text as warm/cold/unknown from cache "
        "markers (UP-TO-DATE/FROM-CACHE vs executed tasks). "
        "Unverified heuristic: marker wording varies by build tool; "
        "check the returned evidence lines.",
        {"log_text": {"type": "string",
                      "description": "Build log text to classify"}},
        required=["log_text"],
    ),
    _tool(
        "catalog_search",
        "Search this repo's catalog.json (skills, connectors, scripts, "
        "docs, templates, artifacts, MCP tools) by keywords; every "
        "word must match name/kind/path/description.",
        {"query": {"type": "string",
                   "description": "Keywords, e.g. 'termux skill'"},
         "limit": {"type": "integer",
                   "description": "Max results (default 20)"}},
        required=["query"],
    ),
    _tool(
        "grill_template",
        "Format clarifying questions as a numbered grill with "
        "bracketed defaults (reply 'y' accepts all).",
        {"topic": {"type": "string"},
         "questions": {
             "type": "array",
             "description": "Strings, or {question, default} objects",
             "items": {"type": ["string", "object"]}}},
        required=["topic", "questions"],
    ),
]
TOOL_NAMES = {tool["name"] for tool in TOOLS}


def grill_template(topic: str, questions: list) -> str:
    lines = [f"Before I start on {topic}, a few decisions "
             f"(defaults in brackets — reply 'y' to accept all):", ""]
    for i, item in enumerate(questions, 1):
        if isinstance(item, dict):
            question = str(item.get("question", "")).strip()
            default = str(item.get("default", "your call")).strip()
        else:
            question, default = str(item).strip(), "your call"
        if not question.endswith("?"):
            question += "?"
        lines.append(f"{i}. {question} [default: {default}]")
    lines += ["", "Reply 'y' for all defaults, or override by number "
              "(e.g. '2: no, do X instead')."]
    return "\n".join(lines)


def _contrast_check(args: dict) -> str:
    level = contrast.normalize_level(str(args.get("level") or "AA"))
    pairs = args.get("pairs")
    if not pairs:
        if args.get("fg") is None or args.get("bg") is None:
            raise ValueError("contrast_check needs 'pairs' or 'fg'+'bg'")
        pairs = [{"name": args.get("name"), "fg": args["fg"],
                  "bg": args["bg"]}]
    results = []
    for pair in pairs:
        if not isinstance(pair, dict) or "fg" not in pair \
                or "bg" not in pair:
            raise ValueError("each pair needs 'fg' and 'bg'")
        name = pair.get("name")
        result = contrast.assess(str(pair["fg"]), str(pair["bg"]),
                                 str(name) if name is not None else None)
        result["passes_level"] = contrast.passes_level(result, level)
        results.append(result)
    return json.dumps({
        "level": level,
        "all_pass": all(r["passes_level"] for r in results),
        "pairs": results,
    }, indent=2)


def catalog_search(query: str, limit: int = 20) -> dict:
    """Keyword search over the repo catalog.json (all words must match)."""
    words = query.lower().split()
    if not words:
        raise ValueError("catalog_search needs a non-empty query")
    catalog = json.loads((ROOT / "catalog.json").read_text(
        encoding="utf-8"))
    items = catalog.get("items", []) if isinstance(catalog, dict) else []
    matches = []
    for item in items:
        haystack = " ".join(str(item.get(k, "")) for k in
                            ("name", "kind", "path", "description"))
        if all(word in haystack.lower() for word in words):
            matches.append({k: item.get(k) for k in
                            ("name", "kind", "path", "description")})
    # Exact-name matches first, then catalog order.
    matches.sort(key=lambda m: str(m["name"]).lower() != query.lower())
    return {"query": query, "count": len(matches),
            "items": matches[:max(0, limit)]}


def call_tool(name: str, args: dict) -> str:
    """Dispatch a tool call; return text content. Raises on bad input."""
    if name == "secret_scan":
        hits = secret_scan.scan_paths(args.get("paths") or ["."])
        if not hits:
            return "no secrets found"
        return "\n".join(f"{h['path']}:{h['line']}: {h['pattern']}"
                         for h in hits)
    if name == "estimate_predict":
        history = estimate.load_history(args.get("history_path")
                                        or "history.json")
        result = estimate.predict(float(args["median"]), str(args["class"]),
                                  history)
        return json.dumps(result, indent=2)
    if name == "estimate_record":
        entry = estimate.record(str(args["class"]),
                                float(args["predicted"]),
                                float(args["actual"]),
                                args.get("history_path") or "history.json")
        return json.dumps(entry, indent=2)
    if name == "estimate_stats":
        history = estimate.load_history(args.get("history_path")
                                        or "history.json")
        return json.dumps(estimate.stats(history), indent=2)
    if name == "kanban_count":
        items = kanban.load_items(str(args["path"]))
        return json.dumps(kanban.count_by_status(items), indent=2)
    if name == "kanban_next_id":
        items = kanban.load_items(str(args["path"]))
        return kanban.next_id(items, str(args.get("prefix") or "s"))
    if name == "kanban_check_refill":
        items = kanban.load_items(str(args["path"]))
        result = kanban.check_refill(
            items,
            int(args["threshold"]) if args.get("threshold") is not None
            else 10,
            int(args["target"]) if args.get("target") is not None else 100,
            str(args.get("status") or "todo"))
        return json.dumps(result, indent=2)
    if name == "contrast_check":
        return _contrast_check(args)
    if name == "warm_path_check":
        return json.dumps(
            warm_path_check.classify(str(args["log_text"])), indent=2)
    if name == "catalog_search":
        return json.dumps(catalog_search(
            str(args["query"]),
            int(args["limit"]) if args.get("limit") is not None else 20),
            indent=2)
    if name == "grill_template":
        return grill_template(str(args["topic"]), list(args["questions"]))
    raise ValueError(f"unknown tool: {name}")


def negotiate_protocol_version(client_version) -> str:
    """Client's version if supported, else latest this server speaks."""
    if client_version in SUPPORTED_PROTOCOL_VERSIONS:
        return client_version
    return LATEST_PROTOCOL_VERSION


def handle(message: dict) -> dict | None:
    """Handle one JSON-RPC message; None means no response (notification)."""
    method = message.get("method", "")
    msg_id = message.get("id")
    params = message.get("params") or {}

    def result(value) -> dict:
        return {"jsonrpc": "2.0", "id": msg_id, "result": value}

    def error(code: int, text: str) -> dict:
        return {"jsonrpc": "2.0", "id": msg_id,
                "error": {"code": code, "message": text}}

    if method == "initialize":
        return result({
            "protocolVersion": negotiate_protocol_version(
                params.get("protocolVersion")),
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "agent-tools",
                           "version": SERVER_VERSION},
            "instructions": INSTRUCTIONS,
        })
    if method.startswith("notifications/"):
        return None
    if method == "ping":
        return result({})
    if method == "tools/list":
        return result({"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name", "")
        if name not in TOOL_NAMES:
            return error(-32602, f"unknown tool: {name}")
        try:
            text = call_tool(name, params.get("arguments") or {})
        except Exception as exc:  # tool errors are results, not crashes
            return result({"content": [{"type": "text",
                                         "text": f"error: {exc}"}],
                           "isError": True})
        return result({"content": [{"type": "text", "text": text}],
                       "isError": False})
    if msg_id is None:
        return None
    return error(-32601, f"method not found: {method}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="agent-tools MCP server (stdio, JSON-RPC 2.0). "
                    "With no arguments it serves MCP on stdin/stdout; "
                    "path arguments to tools resolve relative to this "
                    "process's working directory.",
        epilog="Tools: " + ", ".join(sorted(TOOL_NAMES)) + ". "
               "Supported protocol versions: "
               + ", ".join(SUPPORTED_PROTOCOL_VERSIONS) + ".")
    parser.add_argument("--version", action="version",
                        version=f"agent-tools-mcp {SERVER_VERSION}")
    parser.parse_args(argv)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response = {"jsonrpc": "2.0", "id": None,
                        "error": {"code": -32700, "message": "parse error"}}
            print(json.dumps(response), flush=True)
            continue
        response = handle(message)
        if response is not None:
            print(json.dumps(response), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
