#!/usr/bin/env python3
"""Call the GitHub REST API with a stored PAT (Muse) or GITHUB_TOKEN (general agents).

The real token never enters this process. dynamic_credentials places an
hsurr: surrogate in the Authorization header and Muse swaps in the real
credential only on an approved request to api.github.com.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request

import os
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
try:
    from dynamic_credentials import add_surrogate_to_request, read_json_response
except ImportError:  # general agent: fall back to GITHUB_TOKEN from the environment
    add_surrogate_to_request = None
    def read_json_response(response):
        return json.loads(response.read().decode() or "{}")

def _authorize(req):
    """Muse: hsurr: surrogate (real token never in-process). Else: env token."""
    if add_surrogate_to_request is not None:
        add_surrogate_to_request(req, CONNECTOR, allowed_hosts=[HOST])
    elif os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    else:
        raise SystemExit("No Muse credential helper and GITHUB_TOKEN is unset")

HOST = "api.github.com"
CONNECTOR = "custom.github-pat"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def request(method: str, path: str, body: dict | None = None) -> dict:
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("path must be an absolute API path like /user")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        f"https://{HOST}{path}",
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "agent-tools-github-pat",
        },
    )
    _authorize(req)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as response:
            return {"status": response.status, "body": read_json_response(response)}
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"message": raw[:500]}
        return {"status": error.code, "body": parsed}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("whoami", help="GET /user")

    repo = sub.add_parser("repo", help="GET /repos/{owner}/{repo}")
    repo.add_argument("owner")
    repo.add_argument("repo")

    pr = sub.add_parser("create-pr", help="POST /repos/{owner}/{repo}/pulls")
    pr.add_argument("owner")
    pr.add_argument("repo")
    pr.add_argument("--title", required=True)
    pr.add_argument("--head", required=True)
    pr.add_argument("--base", default="main")
    pr.add_argument("--body", default="")

    generic = sub.add_parser("request", help="Generic API request, JSON body on stdin")
    generic.add_argument("method", choices=["GET", "POST", "PUT", "PATCH", "DELETE"])
    generic.add_argument("path")
    generic.add_argument("--stdin", action="store_true", help="read JSON body from stdin")

    args = parser.parse_args()

    if args.command == "whoami":
        result = request("GET", "/user")
        body = result["body"] if isinstance(result["body"], dict) else {}
        result["body"] = {k: body.get(k) for k in ("login", "id", "type", "html_url")}
    elif args.command == "repo":
        result = request("GET", f"/repos/{args.owner}/{args.repo}")
        body = result["body"] if isinstance(result["body"], dict) else {}
        result["body"] = {
            k: body.get(k)
            for k in ("full_name", "private", "default_branch", "html_url", "permissions")
        }
    elif args.command == "create-pr":
        result = request(
            "POST",
            f"/repos/{args.owner}/{args.repo}/pulls",
            {"title": args.title, "head": args.head, "base": args.base, "body": args.body},
        )
    else:
        raw = sys.stdin.read().strip() if args.stdin else ""
        result = request(args.method, args.path, json.loads(raw) if raw else None)

    print(json.dumps(result, indent=2))
    return 0 if result["status"] < 400 else 1


if __name__ == "__main__":
    raise SystemExit(main())
