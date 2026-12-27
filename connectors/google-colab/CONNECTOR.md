# Google Colab connector (tunnel API + hosted MCP)

Drive Google Colab from an agent: list/assign/execute/unassign runtimes
(`bin/tunnel.py`) and call the hosted Colab MCP endpoint
(`bin/client.py`, `https://colaboratory.googleapis.com/mcp`).

**Status: unofficial surface.** The tunnel API is the consumer Colab web
API, not a published developer API; it can change or break without
notice, and heavy automation may run into Colab's terms and quotas.
Treat runtimes as ephemeral: checkpoint expensive work out of the
runtime (see the `ephemeral-remote-compute` skill), never assume a
runtime, its disk, or its proxy token survives.

## The domain boundary — agree it first

Three host families appear here, and users differ on which are allowed:

| Route | Host | Notes |
|---|---|---|
| Hosted MCP | `colaboratory.googleapis.com` | googleapis.com; preferred where it covers the need |
| Runtime proxy | `*.prod.r.colab.dev` | where kernel execution actually happens (`exec-state`) |
| Tunnel assign/list | `colab.research.google.com` | a **google.com subdomain** |

One real user boundary, as an example to re-agree: *no google.com
subdomains — runtime proxy (`*.prod.r.colab.dev`) and googleapis.com
only.* Under that boundary, `tunnel.py list/assign/unassign` are out;
`exec-state` (saved proxy info only) and the MCP client are in. Whatever
the boundary, state which hosts a command will touch before running it.

## Setup (persistent OAuth, user-owned client)

The durable route is the user's own GCP project + Web OAuth client, with
the refresh token in secure storage minting ~1-hour access tokens:

1. User creates a GCP project, enables the Colaboratory API, creates a
   Web OAuth client, and registers the agent platform's OAuth callback
   as a redirect URI (Muse: `https://agent.meta.ai/api/hatch/oauth/callback`).
2. Consent screen **In production** (unverified is fine for a
   single-user client): Testing status imposes a 7-day refresh-token
   expiry. Only the owner should use this client.
3. Register the connection in secure storage (Muse:
   `credentials.request_api_access`, `oauth2_code`, issuer
   `accounts.google.com`, token endpoint
   `https://accounts.google.com/o/oauth2/token` — the legacy path,
   because some platforms require auth+token on one issuer domain).
   API hosts: `colaboratory.googleapis.com`,
   `colab.research.google.com`, `colab.pa.googleapis.com` (drop the
   google.com host if the user's boundary excludes it and the route
   still works for them).
4. Helpers read the connector id from `COLAB_CONNECTOR_ID`
   (default `custom.google-colab`). General agents without a vault can
   set `COLAB_ACCESS_TOKEN` (short-lived; from their own secret store,
   never committed or logged).

### Scopes — what each is for, minimize deliberately

Verified-working set from a real deployment:
`openid`, `userinfo.profile`, `userinfo.email`, `cloud-platform`,
`colaboratory`, `drive.file` (all under
`https://www.googleapis.com/auth/…`). That set is wider than ideal.
`auth/colaboratory` is the Colab scope — note the spelling, one `l`;
the double-`l` spelling fails with `Error 400 invalid_scope`.
`cloud-platform` is broad; `drive.file` only matters if notebooks/files
go through Drive. A narrower set may work for MCP-only use but is
**unverified** here: if you trim scopes, prove it with the harmless
read below and record the result. Explain every scope to the user
before they consent; never accept a wide set by default.

## Use

Prove access with a harmless read before changing anything —
"connected" in a settings page does not mean the token works:

```bash
python3 bin/client.py call-tool --name get_subscription --arguments-file args.json
python3 bin/tunnel.py list            # google.com route; see boundary above
```

```bash
python3 bin/tunnel.py assign <notebook-uuid>   # saves proxy state (0600)
python3 bin/tunnel.py exec cell.py             # via assignments + proxy
python3 bin/tunnel.py exec-state cell.py       # proxy only, no tunnel call
python3 bin/tunnel.py unassign <endpoint>
python3 bin/client.py list-tools
```

- State file: `COLAB_STATE_FILE`, default
  `~/.cache/agent-tools/colab-tunnel-state.json`, written `0600`. It
  contains the runtime proxy bearer token — never print, commit, or
  share it. `list` is read-only; `--save-state` opts into writing it.
- `exec`/`exec-state` need the optional `colab_cli` package for the
  kernel websocket; list/assign/unassign are stdlib-only.
- Quota project: with your own OAuth client your project is implicit,
  no header needed. Set `COLAB_QUOTA_PROJECT` only if the MCP endpoint
  demands `x-goog-user-project` (that project needs the Colaboratory
  API enabled).
- `client.py` only calls tools in its `ALLOWED_TOOLS` set; inspect a
  new tool's schema (`list-tools`) before adding its exact name.

## Failure modes worth knowing

- **401 after ~1 hour / refresh not working**: access tokens live ~1h;
  if refresh breaks, calls 401 even though the connection shows
  connected. Re-prove with the harmless read; reconnect the credential
  only after checking host/scope/placement. In one deployment,
  persistence looked proven and then 401'd again 30 minutes later —
  label persistence unverified until observed across several hours.
- **Proxy 404**: usually an expired proxy token, not a dead runtime.
  Refresh state (re-list/re-assign) before concluding the runtime or
  its cache is gone.
- **`invalid_scope`**: check `auth/colaboratory` spelling first.
- After a failed/timed-out write (assign, execute, unassign), read
  current state before retrying — the first request may have completed.

## Routes that do not work (verified dead ends)

- **Colab CLI's bundled OAuth client** in a platform connector: its
  registered redirect is localhost-only, so platform callbacks fail
  with `redirect_uri_mismatch`. You need your own client (above).
- **Notebook/runtime proxy token as an API credential**: a token taken
  from inside a notebook authenticates to that runtime's proxy, not to
  the Colab API from outside (401).
- **Pasted 1-hour access token**: works for the tunnel until it
  expires, and the MCP endpoint may additionally demand a quota
  project with the Colaboratory API enabled. Fine as a backup, not a
  foundation.

## Rules that travel with this connector

- Credentials in secure storage / environment only, referenced by name;
  never in chat, docs, argv, or logs. Redirects disabled on
  authenticated requests.
- Paste-in update/status cells over replacement notebooks when a
  runtime is warm; preserve expensive caches by exporting them with
  checksums before the runtime dies.
- Prefer prebuilt artifacts and CI runners for repeatable compute;
  Colab is for interactive/ephemeral GPU-CPU bursts.
