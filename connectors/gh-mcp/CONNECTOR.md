# gh-mcp (GitHub public search) (template)

- Wraps [raystyle/gh-mcp](https://github.com/raystyle/gh-mcp), a read-only
  MCP server (stdio) that searches **public** GitHub repositories, code,
  commits, issues and pull requests, and reads files, issues, PRs and
  commits. Stars are first-class: `search_repositories` takes GitHub
  qualifiers (`stars:>500`, `language:`, `topic:`) and `sort: "stars"`.
  It cannot write to GitHub, star/unstar, or see private repositories —
  pair it with the [github-pat](../github-pat/) connector for writes.
- Authentication: Muse agents get it for free — the helper fetches a
  Secure Vault `hsurr:` surrogate for the registered credential named by
  `GH_MCP_CREDENTIAL` (default `custom.github-pat`, the same registration
  the [github-pat](../github-pat/) connector uses) and passes only that
  surrogate to the server as `GITHUB_PAT`; the egress proxy swaps in the
  real token only on approved requests to api.github.com. No raw token
  enters any process environment, and the user does not re-enter the PAT.
  That enables `search_code` and the higher authenticated rate limits
  (unauthenticated limits bite fast on a shared egress IP). General
  agents without Muse's credential helper fall back to unauthenticated
  with a stderr warning; everything except `search_code` still works.
  `--no-auth` / `GH_MCP_NO_AUTH=1` forces unauthenticated. Least
  privilege note: point `GH_MCP_CREDENTIAL` at a read-only PAT if you
  have one — with a write-capable PAT, the pinned read-only server code
  is the control that keeps it from writing, so inspect before updating
  the pin.
- Muse setup: copy this folder to
  `~/workspace/custom-connectors/custom.gh-mcp/` (no credential
  registration; `require_auth: false`). General setup: use `bin/gh_mcp.py`
  as-is from anywhere.

## Install the server (pinned)

Inspect the source before running it — token handling, observability,
new tools — then pin the commit you reviewed:

```bash
uv tool install git+https://github.com/raystyle/gh-mcp@3e6868acb7b57ccc1a479381518bd4660dbe761e
gh-mcp --version   # 0.6.0 at the pin above
```

No install also works: the helper falls back to
`uvx --from git+https://github.com/raystyle/gh-mcp@3e6868acb7b57ccc1a479381518bd4660dbe761e gh-mcp`
(first run builds the environment and can take minutes; the installed
tool starts in seconds). Requires [uv](https://docs.astral.sh/uv/).

## Use

```text
python3 bin/gh_mcp.py status
python3 bin/gh_mcp.py list-tools
python3 bin/gh_mcp.py search-repos 'mcp server stars:>500 language:python' --limit 10
python3 bin/gh_mcp.py call-tool --name search_issues --arguments-json '{"query":"memory leak repo:rust-lang/rust state:open","sort":"reactions"}'
python3 bin/gh_mcp.py call-tool --name get_pull_request --arguments-file <path-to-json>
```

- Allowed tools (allowlist in the helper): `search_repositories`,
  `search_code`, `search_commits`, `search_issues`,
  `search_pull_requests`, `get_file_contents`, `get_issue`,
  `get_pull_request`, `get_commit`. Inputs are in `list-tools` schemas;
  results are compact markdown in `content[0].text`; exit status is 1
  when the result carries `isError`.
- The server's `graph_build`/`graph_query`/`graph_list` tools are blocked:
  they need the `[graph]` extra and `graph_build` clones repositories and
  writes locally. Review and allow them explicitly if you want them.
- `search-repos` defaults to `--sort stars --order desc --limit 20`.
  Queries are capped at 256 characters by the server; `is:public` is added
  automatically. Page with `--page` / the `page` argument (limit max 50).
- Server resolution order: `$GH_MCP_BIN`, then `~/.local/bin/gh-mcp`, then
  `gh-mcp` on PATH, then the pinned `uvx` fallback.

## Environment hygiene (in the helper)

- Caller `GITHUB_PAT`, `GITHUB_TOKEN`, `GH_MCP_BEARER_TOKEN` and
  `OPENOBSERVE_*` are stripped from the child environment: the only
  `GITHUB_PAT` the server sees is the surrogate above, and its opt-in
  OpenObserve observability stays off. Disable
  tool telemetry at install time, before first run — check what a tool
  phones home before it does.
- `NO_PROXY` entries containing `:` are dropped. Some environments export
  bare/bracketed IPv6 entries (`::1`, `[::1]`) that crash httpx at server
  startup (`InvalidURL: Invalid port ':1]'`), which looks like the MCP
  server hanging on initialize. Hostname/IPv4 entries and the proxy
  itself are kept.
- `GH_MCP_DATA_DIR` defaults to a `data/` folder beside this connector.

## Verify / recover

- Verified 2026-12-28 against the pin above: `status` (authenticated via
  surrogate), `list-tools` (9 allowed, 3 graph blocked), live
  `search-repos` sorted by stars, authenticated `search_code`,
  `--no-auth` `search_code` token-guidance error, `graph_build` refused.
  Unit tests for the env hygiene, surrogate injection and allowlist live
  in `tests/test_gh_mcp.py`.
- Rate limit (HTTP 403): the error states the retry wait — honour it,
  batch and narrow queries instead of retrying in a loop.
- Hang on initialize: check the `NO_PROXY` note above, then
  `gh-mcp --version`.
- To update: inspect the new commit's diff first, reinstall with the new
  pin, and update the pin in the helper and this doc together. New server
  tools stay blocked until reviewed and added to `ALLOWED_TOOLS`.
