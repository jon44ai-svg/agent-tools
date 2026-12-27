# agent-tools MCP server

Dependency-free [MCP](https://modelcontextprotocol.io) server over stdio
(JSON-RPC 2.0, Python stdlib only — no `pip install` needed).

```bash
python3 mcp/agent_tools_mcp.py   # from the repo root; speaks stdio
```

## Tools

| Tool | Arguments | Returns |
| --- | --- | --- |
| `secret_scan` | `paths?: string[]` (default `["."]`) | `path:line: pattern-name` hits, never secret values |
| `estimate_predict` | `median: number`, `class: string`, `history_path?: string` | Adjusted median + 80% interval (Bayesian lognormal) |
| `kanban_count` | `path: string` | Counts by status from a JSONL kanban (last line per id wins) |
| `grill_template` | `topic: string`, `questions: (string \| {question, default})[]` | Numbered clarifying questions with bracketed defaults |

The server imports its logic from `../scripts/`, so the CLI tools and the
MCP tools always agree. Keep `mcp/` and `scripts/` together.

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
