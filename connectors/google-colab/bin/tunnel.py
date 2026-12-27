#!/usr/bin/env python3
"""Drive the consumer Colab tunnel API with a stored OAuth access token.

Commands:
  list [--save-state]  list runtime assignments (read-only unless saving)
  assign <nbh-uuid>    assign a CPU runtime, save proxy info to state file
  exec <code-file>     execute a Python file in the assigned kernel
  exec-state <file>    execute via saved proxy info only (no tunnel call)
  unassign <endpoint>  release a runtime

Hosts and the google.com boundary: list/assign/unassign talk to
colab.research.google.com (a google.com subdomain). Some users refuse
google.com-subdomain access for Colab; for them, exec-state is the
compliant path — it uses only the runtime proxy URL saved in the state
file (*.prod.r.colab.dev) and makes no tunnel call. Agree the boundary
with your user before choosing a route; see ../CONNECTOR.md.

Auth: Muse secure-vault surrogate (connector id from COLAB_CONNECTOR_ID,
default custom.google-colab), or COLAB_ACCESS_TOKEN from the environment
for general agents (short-lived ~1h; prefer a secret store, never commit
or log it). The runtime proxy token in the state file is a bearer secret:
the file is written 0600, the token is never printed, and an expired
proxy token surfaces as a proxy 404 — that does not mean the runtime died.
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
try:
    from dynamic_credentials import add_surrogate_to_request
except ImportError:  # general agent: fall back to COLAB_ACCESS_TOKEN
    add_surrogate_to_request = None

PROVIDER = os.environ.get("COLAB_CONNECTOR_ID", "custom.google-colab")
DOMAIN = "https://colab.research.google.com"
HOST = "colab.research.google.com"
STATE = Path(os.environ.get(
    "COLAB_STATE_FILE",
    "~/.cache/agent-tools/colab-tunnel-state.json")).expanduser()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused; verify the endpoint")


def authorize(req):
    if add_surrogate_to_request is not None:
        add_surrogate_to_request(req, PROVIDER, allowed_hosts=[HOST])
    elif os.environ.get("COLAB_ACCESS_TOKEN"):
        req.add_header("Authorization",
                       "Bearer " + os.environ["COLAB_ACCESS_TOKEN"])
    else:
        raise SystemExit(
            "No Muse credential helper and COLAB_ACCESS_TOKEN is unset")


def call(url, method="GET", headers=None, data=None, timeout=120):
    h = {"Accept": "application/json", "X-Colab-Client-Agent": "colab-cli"}
    if headers:
        h.update(headers)
    if method == "POST" and data is None:
        data = b"{}"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    authorize(req)
    try:
        with urllib.request.build_opener(NoRedirect()).open(
                req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise RuntimeError(
            f"HTTP {e.code} {method} {url.split('?')[0]}: {body[:400]}")
    if body.startswith(")]}'"):  # XSSI prefix
        body = body[5:].lstrip("\n")
    return json.loads(body) if body.strip() else {}


def nbh_b64(u):
    return base64.urlsafe_b64encode(uuid.UUID(u).bytes).decode().rstrip("=")


def assign_url(nbh):
    return f"{DOMAIN}/tun/m/assign?nbh={nbh_b64(nbh)}&authuser=0"


def save_state(d, path=STATE):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f)


def load_state(path=STATE):
    return json.loads(Path(path).read_text())


def assignments():
    return call(f"{DOMAIN}/tun/m/assignments?authuser=0").get(
        "assignments", [])


def execute(assignment, code_file, timeout=120):
    info = assignment["runtimeProxyInfo"]
    try:
        from colab_cli.runtime import ColabRuntime
    except ImportError:
        raise SystemExit(
            "exec needs the colab_cli package (pip install colab-cli or "
            "your platform equivalent); list/assign/unassign do not")
    rt = ColabRuntime(url=info["url"], token=info["token"])
    code = Path(code_file).read_text()
    for o in rt.execute_code(code, timeout=timeout):
        if o.get("output_type") == "stream":
            print(o.get("text", ""), end="")
        elif o.get("output_type") == "error":
            print("ERROR", o.get("ename"), o.get("evalue"))
            print("\n".join(o.get("traceback", [])))
        elif "text/plain" in o.get("data", {}):
            print(o["data"]["text/plain"])
    sys.stdout.flush()
    os._exit(0)  # kernel client channels hang on shutdown


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_list = sub.add_parser("list", help="list assignments (read-only)")
    p_list.add_argument("--save-state", action="store_true",
                        help="also save the first assignment to the "
                             "state file (contains a proxy bearer token)")
    p_assign = sub.add_parser("assign", help="assign a CPU runtime")
    p_assign.add_argument("nbh_uuid")
    for name in ("exec", "exec-state"):
        p = sub.add_parser(name, help=f"{name} a Python file in the kernel")
        p.add_argument("code_file")
        p.add_argument("--timeout", type=int, default=120)
    p_un = sub.add_parser("unassign", help="release a runtime")
    p_un.add_argument("endpoint")
    args = parser.parse_args(argv)

    if args.command == "list":
        rows = assignments()
        for a in rows:
            print(a.get("endpoint"), a.get("accelerator"),
                  a.get("variant"), a.get("machineShape"))
        print("count", len(rows))
        if rows and args.save_state:
            save_state(rows[0])
            print("state saved to", STATE)
    elif args.command == "assign":
        d = call(assign_url(args.nbh_uuid))
        if "endpoint" not in d:  # first GET returns an xsrf token; POST it
            d = call(assign_url(args.nbh_uuid), method="POST",
                     headers={"X-Goog-Colab-Token": d["token"]}, timeout=600)
        save_state(d)
        print("assigned", d.get("endpoint"), d.get("accelerator"),
              d.get("variant"))
    elif args.command == "exec":
        rows = assignments()
        if not rows:
            raise SystemExit("no assignment; run assign first")
        save_state(rows[0])
        execute(rows[0], args.code_file, args.timeout)
    elif args.command == "exec-state":
        execute(load_state(), args.code_file, args.timeout)
    elif args.command == "unassign":
        url = f"{DOMAIN}/tun/m/unassign/{args.endpoint}?authuser=0"
        d = call(url)
        if "token" not in d:
            raise SystemExit(f"unassign: no xsrf token in response: "
                             f"{sorted(d)}")
        call(url, method="POST",
             headers={"X-Goog-Colab-Token": d["token"]})
        print("unassigned", args.endpoint)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
