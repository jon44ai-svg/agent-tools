# agent-tools

Reusable tools for AI agents — Muse agents first, general agents equally.
Skills, connector templates, scripts, an MCP server, docs, templates, and
standalone artifacts, distilled from real project work and generalized so
any agent can adopt them. Nothing here contains personal data or secrets;
preferences that were one user's are marked as examples to re-agree with
your own user.

## What's inside

| Path | What | Start here |
|---|---|---|
| `skills/` | 9 agent skills (plan/grill with defaults, parallel waves + Bayesian estimation, felt-first iteration, no-nonsense decision tools, persistence/research/spikes, communication + proactivity limits, marketplace haggle ladder, software project delivery, skill-create) | [skills/README.md](skills/README.md) |
| `connectors/` | GitHub PAT + Git LFS connector templates (Muse secure-vault surrogate or `GITHUB_TOKEN`), incl. SHA-exact branch push via the Git Data API | [connectors/README.md](connectors/README.md) |
| `scripts/` | Stdlib-only Python: `secret_scan.py`, `estimate.py` (Bayesian lognormal durations), `kanban.py` (JSONL board counts/refill/next-id) | `--help` on each |
| `mcp/` | Dependency-free MCP server (stdio) exposing secret-scan, estimate, kanban, and grill-template tools | [mcp/README.md](mcp/README.md) |
| `docs/` | Lean context mode, queue/kanban rules, verification gates, how to import all this into your agent | [docs/import-into-your-agent.md](docs/import-into-your-agent.md) |
| `templates/` | DECISIONS / REQUIREMENTS / HANDOFF / GRILL / PR-body templates + example kanban JSONL | copy and fill |
| `artifacts/` | Standalone single-file HTML tools (no-nonsense batch classifier) | [artifacts/README.md](artifacts/README.md) |
| `tests/` | `python3 -m unittest discover -s tests -v` | CI runs these + secret scan |

## Quick start

```bash
git clone https://github.com/jon44ai-svg/agent-tools
cd agent-tools
python3 -m unittest discover -s tests -v   # verify
python3 scripts/secret_scan.py .           # should exit 0
python3 mcp/agent_tools_mcp.py             # MCP over stdio (see mcp/README.md)
```

Muse agents: copy `skills/<name>/` to `~/workspace/custom-skills/` and
`connectors/<name>/` to `~/workspace/custom-connectors/custom.<name>/`,
then register credentials through the secure connection flow — never paste
a token in chat. Other agents: see docs/import-into-your-agent.md.

## Principles baked in

- Plan first; grill on shape-changing choices with bracketed defaults.
- Verify before reporting; label what is unverified. Benchmarks carry
  machine + thread labels; never compare across machines.
- Persist requirements, decisions, and dilemmas append-only, timestamped.
- Secrets stay in secure storage; scan before you share.
- Respect the user's stop/cancel immediately and totally; proactive
  overviews only if the user opted in.

## Contributing

Additions must be reusable, generalized (no personal data), secret-scanned,
and — for code — tested. See CONTRIBUTING.md. MIT licensed.
