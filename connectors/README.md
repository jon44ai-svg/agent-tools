# Connectors

Reusable connector templates for agents that need service access without a
built-in integration. The credential connectors have two auth modes, same scripts; gh-mcp reuses the github-pat credential via surrogate. The local-tool connectors (codegraph, lean-context) need no credential at all (`require_auth: false`) — their docs carry the permission posture instead: what Muse should allow, what is install-time-only, and what must never be allowed (telemetry hosts):

- **Muse agents**: register the credential through Muse's secure
  connection flow (`credentials.request_api_access`, api_key, bearer header).
  The scripts place an `hsurr:` surrogate; the real token never enters the
  agent process and is swapped in only on approved requests to the
  registered host.
- **General agents**: set `GITHUB_TOKEN` in the environment (from your own
  secret store — never commit it, never paste it in chat/logs).

| Connector | What it does |
|---|---|
| [github-pat](github-pat/) | GitHub REST API: whoami, repo, create-pr, generic request; `push_branch.py` pushes a local branch via the Git Data API (SHA-exact, refuses non-fast-forward) when raw `git push` can't use the stored token; `github_release.py` creates a release and uploads assets (`--owner --repo --tag --name --notes-file --asset … [--draft]`), reading back before any retry and verifying asset digests reported by the API (Muse credential must also allow `uploads.github.com`, or use `GITHUB_TOKEN`) |
| [gh-mcp](gh-mcp/) | Read-only public-GitHub search/read via the pinned raystyle/gh-mcp MCP server: repositories by stars/qualifiers, commits, issues, PRs, files. Authenticated via Secure Vault surrogate (no raw token in env), so `search_code` and higher rate limits work; unauthenticated fallback for general agents |
| [github-lfs](github-lfs/) | Git LFS batch API upload + download-check; pre-signed hrefs get file bytes with no credential header |
| [google-colab](google-colab/) | Google Colab tunnel API (list/assign/exec/unassign) + hosted MCP client, user-owned OAuth client; unofficial surface, domain-boundary and dead-route notes included |
| [codegraph](codegraph/) | Local CodeGraph code intelligence (symbols/callers/impact, CLI+MCP): Muse-allowed with no credential and no runtime network; helper forces `CODEGRAPH_TELEMETRY=0`, telemetry host must never be allowed; Rattle (.rt) via fork branch until upstream merges |
| [lean-context](lean-context/) | sqz tool-output compression + octocode local RAG in small-model config; offline env baked into the helper, no credentials |

## Rules that travel with these

- Fine-grained PAT, least privilege: Contents + Pull requests (+ Workflows
  only if you push workflow files) read/write, scoped to the repos needed.
- Redirects disabled on authenticated requests; verify the endpoint instead.
- On 401/403 check scopes/host first; only then re-register the credential.
- After a failed/timed-out write, read current state before retrying — the
  first request may have completed.
- Empty-repo gotcha: the Git Data API refuses writes to an empty repo.
  Create one bootstrap commit via the Contents API, then
  `push_branch.py --base none --force` to replace it with real history.
- Deleted-file tree entries must carry the old mode (GitHub rejects
  `000000`); commit messages must keep their exact trailing newline for
  SHA-identical recreation. `push_branch.py` already handles both.
