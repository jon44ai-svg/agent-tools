#!/usr/bin/env python3
"""Dependency-free MCP server (stdio, JSON-RPC 2.0, stdlib only).

Run from the repo root:
    python3 mcp/agent_tools_mcp.py

Tools: secret_scan, estimate_predict, kanban_count, grill_template.
Logic is imported from ../scripts/ so CLI and MCP never drift.
See mcp/README.md for client configuration snippets.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
PROTOCOL_VERSION = "2024-11-05"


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

TOOLS = [
    {
        "name": "secret_scan",
        "description": "Scan files/dirs for likely secrets. Returns "
                       "path:line + pattern name, never secret values.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "paths": {"type": "array", "items": {"type": "string"},
                          "description": "Files or dirs (default ['.'])"},
            },
        },
    },
    {
        "name": "estimate_predict",
        "description": "Bayesian lognormal duration estimate: adjusted "
                       "median + 80% interval from per-class history.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "median": {"type": "number",
                           "description": "Raw median estimate"},
                "class": {"type": "string", "description": "Task class"},
                "history_path": {"type": "string",
                                 "description": "History JSON path"},
            },
            "required": ["median", "class"],
        },
    },
    {
        "name": "kanban_count",
        "description": "Count JSONL kanban items by status "
                       "(last line per id wins).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "items.jsonl"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "grill_template",
        "description": "Format clarifying questions as a numbered grill "
                       "with bracketed defaults (reply 'y' accepts all).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string"},
                "questions": {
                    "type": "array",
                    "description": "Strings, or {question, default} objects",
                    "items": {"type": ["string", "object"]},
                },
            },
            "required": ["topic", "questions"],
        },
    },
]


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
    if name == "kanban_count":
        items = kanban.load_items(str(args["path"]))
        return json.dumps(kanban.count_by_status(items), indent=2)
    if name == "grill_template":
        return grill_template(str(args["topic"]), list(args["questions"]))
    raise ValueError(f"unknown tool: {name}")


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
            "protocolVersion": params.get("protocolVersion",
                                          PROTOCOL_VERSION),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "agent-tools", "version": "0.1.0"},
        })
    if method.startswith("notifications/"):
        return None
    if method == "ping":
        return result({})
    if method == "tools/list":
        return result({"tools": TOOLS})
    if method == "tools/call":
        try:
            text = call_tool(params.get("name", ""),
                             params.get("arguments") or {})
        except Exception as exc:  # tool errors are results, not crashes
            return result({"content": [{"type": "text",
                                         "text": f"error: {exc}"}],
                           "isError": True})
        return result({"content": [{"type": "text", "text": text}],
                       "isError": False})
    if msg_id is None:
        return None
    return error(-32601, f"method not found: {method}")


def main() -> int:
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
