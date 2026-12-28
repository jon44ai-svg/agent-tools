# agent-tools MCP server

Dependency-free [MCP](https://modelcontextprotocol.io) server over stdio
(JSON-RPC 2.0, Python stdlib only — no `pip install` needed).

```bash
python3 mcp/agent_tools_mcp.py            # from the repo root; speaks stdio
python3 mcp/agent_tools_mcp.py --help     # usage, exits immediately
python3 mcp/agent_tools_mcp.py --version
```

Protocol versions `2024-11-05`, `2025-03-26`, and `2025-06-18` are
supported. On `initialize` the server replies with the client's
protocol version when it is one of those, otherwise with the latest
version it supports (`2025-06-18`), plus an `instructions` summary.
Calling an unknown tool returns JSON-RPC error `-32602`.

## Tools

11 tools:

| Tool | Arguments | Returns | Read-only |
| --- | --- | --- | --- |
| `secret_scan` | `paths?: string[]` (default `["."]`) | `path:line: pattern-name` hits, never secret values | yes |
| `estimate_predict` | `median: number`, `class: string`, `history_path?: string` | Adjusted median + 80% interval (Bayesian lognormal) | yes |
| `estimate_record` | `class: string`, `predicted: number`, `actual: number`, `history_path?: string` | The recorded entry; **writes** (creates/appends the history JSON) | **no** |
| `estimate_stats` | `history_path?: string` | Per-class calibration summary | yes |
| `kanban_count` | `path: string` | Counts by status from a JSONL kanban (last line per id wins) | yes |
| `kanban_next_id` | `path: string`, `prefix?: string` (default `"s"`) | Next free `<prefix><n>` id | yes |
| `kanban_check_refill` | `path: string`, `threshold?: number` (10), `target?: number` (100), `status?: string` (`"todo"`) | `{refill_due, current, needed, message, ...}` | yes |
| `contrast_check` | `pairs?: {name?, fg, bg}[]` **or** `fg`+`bg` (+`name?`), `level?: "AA" \| "AA-large" \| "AAA" \| "AAA-large"` (default `"AA"`) | `{level, all_pass, pairs: [{ratio, aa_normal, aa_large, aaa_normal, aaa_large, passes_level, ...}]}` — WCAG 2.x only, no APCA | yes |
| `warm_path_check` | `log_text: string` | `{verdict, markers, evidence, reason}` — warm/cold/unknown build-log classification (unverified heuristic) | yes |
| `catalog_search` | `query: string`, `limit?: number` (20) | `{query, count, items: [{name, kind, path, description}]}` from this repo's `catalog.json` | yes |
| `grill_template` | `topic: string`, `questions: (string \| {question, default})[]` | Numbered clarifying questions with bracketed defaults | yes |

Read-only is also advertised per tool via the MCP `readOnlyHint`
annotation (`false` only for `estimate_record`).

The server imports its logic from `../scripts/`, so the CLI tools and the
MCP tools always agree. Keep `mcp/` and `scripts/` together.

## Paths and security

This is a **local stdio server**: your MCP client launches it as a child
process, it runs with your privileges, and it makes no network
connections. Treat tool arguments as local file access — in particular,
only connect clients you trust, since `secret_scan` can read any file
the server process can read (it reports locations and pattern names
only, never values) and `estimate_record` can write its history file.

**Path semantics:** every path argument (`paths`, `history_path`,
`path`) is resolved relative to the **server process's current working
directory** — whatever directory the client launched it from — not
relative to this repo and not relative to the client's project, unless
the client happens to launch it there. Defaults (`["."]`,
`"history.json"`) follow the same rule. Pass absolute paths when the
launch directory is uncertain.

## Configuration

Replace `/path/to/agent-tools` with your clone's absolute path.

### Claude Code

```bash
claude mcp add agent-tools -- python3 /path/to/agent-tools/mcp/agent_tools_mcp.py
```

Or in `.mcp.json` at your project root:

```json
{
  "mcpServers": {
    "agent-tools": {
      "command": "python3",
      "args": ["/path/to/agent-tools/mcp/agent_tools_mcp.py"]
    }
  }
}
```

### Muse (custom connector / MCP)

Register it as a stdio MCP server with the same command/args shape:

```json
{
  "mcpServers": {
    "agent-tools": {
      "command": "python3",
      "args": ["/path/to/agent-tools/mcp/agent_tools_mcp.py"]
    }
  }
}
```

### Generic MCP clients

Any client that launches stdio MCP servers works: command `python3`,
single argument the absolute path to `mcp/agent_tools_mcp.py`, no
environment variables, no network access required. The server handles
`initialize`, `notifications/initialized`, `ping`, `tools/list`, and
`tools/call` (newline-delimited JSON-RPC 2.0).

Quick smoke test:

```bash
printf '%s\n%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  | python3 mcp/agent_tools_mcp.py
```
