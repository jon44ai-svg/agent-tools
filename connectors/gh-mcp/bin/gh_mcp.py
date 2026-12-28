#!/usr/bin/env python3
"""CLI client for the local gh-mcp MCP server (raystyle/gh-mcp, pinned).

gh-mcp is a read-only MCP server over stdio that searches public GitHub
repositories (including by stars), code, commits, issues and pull requests,
and reads files/issues/PRs/commits. This client spawns it per invocation,
speaks JSON-RPC, and only allows its nine read-only GitHub tools. The
optional graph tools are blocked: they need the [graph] extra and
graph_build clones repositories and writes locally.

Authentication uses a Muse Secure Vault surrogate, never a raw token:
the helper fetches an ``hsurr:`` surrogate for the registered credential
named by ``GH_MCP_CREDENTIAL`` (default ``custom.github-pat``) and passes
only that surrogate to the child as ``GITHUB_PAT``. The egress proxy swaps
in the real token only on approved requests to api.github.com, which is
the only host the server calls. That enables search_code and the higher
authenticated rate limits. Set ``GH_MCP_NO_AUTH=1`` (or pass ``--no-auth``)
to run unauthenticated; if no surrogate is available (e.g. a general agent
without Muse's credential helper) the client falls back to
unauthenticated with a warning on stderr, and search_code returns the
server's explanatory error.

Environment hygiene for the child:
- GITHUB_PAT / GITHUB_TOKEN / GH_MCP_BEARER_TOKEN from the caller's
  environment are stripped, so a raw token there never reaches the server
  process; the only GITHUB_PAT the child sees is the surrogate above.
- OPENOBSERVE_* are stripped: observability/telemetry stays off.
- NO_PROXY entries containing ':' (bare or bracketed IPv6) are dropped;
  httpx's NO_PROXY parser crashes on them at server startup
  (InvalidURL: Invalid port ':1]'). Hostname/IPv4 entries are kept.
"""

import argparse
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading

PINNED = "git+https://github.com/raystyle/gh-mcp@3e6868acb7b57ccc1a479381518bd4660dbe761e"
ALLOWED_TOOLS = {
    "search_repositories",
    "search_code",
    "search_commits",
    "search_issues",
    "search_pull_requests",
    "get_file_contents",
    "get_issue",
    "get_pull_request",
    "get_commit",
}
STRIP_ENV = (
    "GITHUB_PAT",
    "GITHUB_TOKEN",
    "GH_MCP_BEARER_TOKEN",
    "OPENOBSERVE_URL",
    "OPENOBSERVE_ORG",
    "OPENOBSERVE_AUTH_TOKEN",
)
RPC_TIMEOUT_SECONDS = 60
DEFAULT_CREDENTIAL = "custom.github-pat"
DYNAMIC_CREDENTIALS_DIR = "/opt/muse/skills/custom-connector-setup/bin"


class GhMcpError(RuntimeError):
    """Transport/protocol failure; the call is never replayed automatically."""


def server_command() -> list[str]:
    override = os.environ.get("GH_MCP_BIN", "").strip()
    if override:
        return [override]
    installed = Path.home() / ".local" / "bin" / "gh-mcp"
    if installed.is_file() and os.access(installed, os.X_OK):
        return [str(installed)]
    on_path = shutil.which("gh-mcp")
    if on_path:
        return [on_path]
    uvx = Path.home() / ".local" / "bin" / "uvx"
    uvx_cmd = str(uvx) if uvx.is_file() else shutil.which("uvx")
    if uvx_cmd:
        return [uvx_cmd, "--from", PINNED, "gh-mcp"]
    raise GhMcpError(
        "gh-mcp is not installed and uvx was not found. Install with: "
        f"uv tool install {PINNED}"
    )


def auth_surrogate() -> tuple[str | None, str | None]:
    """(surrogate, credential name) or (None, None) when unavailable.

    The surrogate is an ``hsurr:`` placeholder, not the real token; it is
    only swapped in on approved egress to the credential's registered
    host (api.github.com). Never print or log the returned value.
    """
    if os.environ.get("GH_MCP_NO_AUTH", "").strip() in ("1", "true", "yes"):
        return None, None
    credential = os.environ.get("GH_MCP_CREDENTIAL", "").strip() or DEFAULT_CREDENTIAL
    try:
        if DYNAMIC_CREDENTIALS_DIR not in sys.path:
            sys.path.insert(0, DYNAMIC_CREDENTIALS_DIR)
        from dynamic_credentials import dynamic_credential_entry

        entry = dynamic_credential_entry(credential)
    except Exception as error:  # authd missing, credential not registered, ...
        print(f"warning: no surrogate for {credential} ({error}); "
              "running unauthenticated", file=sys.stderr)
        return None, None
    if entry.get("placement") != "bearer_header":
        print(f"warning: credential {credential} is not bearer_header; "
              "running unauthenticated", file=sys.stderr)
        return None, None
    return str(entry["surrogate"]), credential


def child_env(use_auth: bool = True) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in STRIP_ENV}
    if use_auth:
        surrogate, _credential = auth_surrogate()
        if surrogate:
            env["GITHUB_PAT"] = surrogate
    for name in ("NO_PROXY", "no_proxy"):
        if name in env:
            kept = [e.strip() for e in env[name].split(",") if e.strip() and ":" not in e]
            env[name] = ",".join(kept) if kept else "localhost,127.0.0.1"
    data_dir = Path(
        env.get("GH_MCP_DATA_DIR") or Path(__file__).resolve().parent.parent / "data"
    )
    data_dir.mkdir(parents=True, exist_ok=True)
    env["GH_MCP_DATA_DIR"] = str(data_dir)
    return env


class Client:
    def __init__(self, use_auth: bool = True) -> None:
        self.use_auth = use_auth
        self.proc = subprocess.Popen(
            server_command(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=child_env(use_auth),
        )
        self._lines: queue.Queue[str] = queue.Queue()
        self._stderr: list[str] = []
        threading.Thread(
            target=lambda: [self._lines.put(line) for line in self.proc.stdout],
            daemon=True,
        ).start()
        threading.Thread(
            target=lambda: [self._stderr.append(line) for line in self.proc.stderr],
            daemon=True,
        ).start()
        self._sequence = 0

    def __enter__(self) -> "Client":
        return self

    def __exit__(self, *exc: object) -> None:
        if self.proc.stdin:
            self.proc.stdin.close()
        try:
            self.proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=5)

    def _send(self, message: dict) -> None:
        if self.proc.poll() is not None:
            tail = "".join(self._stderr[-10:]).strip()
            raise GhMcpError(f"gh-mcp exited early (code {self.proc.returncode}): {tail}")
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(message) + "\n")
        self.proc.stdin.flush()

    def rpc(self, method: str, params: dict | None = None) -> dict:
        self._sequence += 1
        request_id = self._sequence
        self._send(
            {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}
        )
        while True:
            try:
                line = self._lines.get(timeout=RPC_TIMEOUT_SECONDS)
            except queue.Empty:
                raise GhMcpError(
                    f"gh-mcp did not answer {method} within {RPC_TIMEOUT_SECONDS}s; "
                    "the call was not replayed"
                ) from None
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if message.get("id") != request_id:
                continue
            if "error" in message:
                raise GhMcpError(f"gh-mcp JSON-RPC error: {json.dumps(message['error'])}")
            result = message.get("result")
            if not isinstance(result, dict):
                raise GhMcpError("gh-mcp returned no result object")
            return result

    def initialize(self) -> dict:
        result = self.rpc(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "gh-mcp-connector", "version": "1"},
            },
        )
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result


def print_result(result: dict) -> int:
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("isError") else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-auth", action="store_true",
                        help="run unauthenticated (no surrogate; search_code off)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="server command, version and allowed tools")
    sub.add_parser("list-tools", help="allowed tools with input schemas")
    call = sub.add_parser("call-tool", help="call one allowed tool")
    call.add_argument("--name", required=True)
    group = call.add_mutually_exclusive_group(required=True)
    group.add_argument("--arguments-json", help="arguments as one JSON object")
    group.add_argument("--arguments-file", type=Path, help="file holding one JSON object")
    search = sub.add_parser("search-repos", help="search_repositories convenience wrapper")
    search.add_argument("query", help="e.g. 'mcp server stars:>500 language:python'")
    search.add_argument("--sort", default="stars",
                        choices=["best", "stars", "forks", "help-wanted-issues", "updated"])
    search.add_argument("--order", default="desc", choices=["desc", "asc"])
    search.add_argument("--limit", type=int, default=20)
    search.add_argument("--page", type=int, default=1)
    args = parser.parse_args()

    if args.command == "status":
        command = server_command()
        version = subprocess.run(
            command + ["--version"], capture_output=True, text=True, timeout=120,
            env=child_env(use_auth=False), check=False,
        )
        surrogate, credential = (None, None) if args.no_auth else auth_surrogate()
        print(json.dumps({
            "command": command,
            "version": version.stdout.strip() or None,
            "pinned": PINNED,
            "allowed_tools": sorted(ALLOWED_TOOLS),
            "authenticated": bool(surrogate),
            "credential": credential,
        }, indent=2))
        return 0 if version.returncode == 0 else 1

    if args.command == "call-tool":
        if args.name not in ALLOWED_TOOLS:
            parser.error(
                f"{args.name!r} is not allowed; allowed: {', '.join(sorted(ALLOWED_TOOLS))}"
            )
        raw = args.arguments_json if args.arguments_json else args.arguments_file.read_text()
        arguments = json.loads(raw)
        if not isinstance(arguments, dict):
            parser.error("arguments must be a JSON object")

    with Client(use_auth=not args.no_auth) as client:
        client.initialize()
        if args.command == "list-tools":
            result = client.rpc("tools/list")
            tools = result.get("tools", [])
            allowed = [t for t in tools if t.get("name") in ALLOWED_TOOLS]
            blocked = sorted(t["name"] for t in tools if t.get("name") not in ALLOWED_TOOLS)
            print(json.dumps({"tools": allowed, "blocked_tools": blocked},
                             ensure_ascii=False, indent=2))
            return 0
        if args.command == "search-repos":
            arguments = {"query": args.query, "sort": args.sort, "order": args.order,
                         "limit": args.limit, "page": args.page}
            return print_result(client.rpc(
                "tools/call", {"name": "search_repositories", "arguments": arguments}))
        return print_result(client.rpc(
            "tools/call", {"name": args.name, "arguments": arguments}))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (GhMcpError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
