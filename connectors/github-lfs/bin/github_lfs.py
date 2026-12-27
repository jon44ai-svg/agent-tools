#!/usr/bin/env python3
"""GitHub Git LFS batch upload/download-check helper.

Auth: custom.github-lfs surrogate (bearer) applied ONLY to github.com batch
requests. Upload/download hrefs returned by the batch API are pre-signed;
file bytes are sent there WITHOUT any credential header.
"""
import argparse, hashlib, json, os, subprocess, sys, urllib.error, urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
try:
    from dynamic_credentials import add_surrogate_to_request, read_response_body
except ImportError:  # general agent: fall back to GITHUB_TOKEN
    add_surrogate_to_request = None
    def read_response_body(response):
        return response.read()

def _authorize(req):
    if add_surrogate_to_request is not None:
        add_surrogate_to_request(req, "custom.github-lfs",
                                 allowed_hosts=["github.com"])
    elif os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    else:
        raise SystemExit("No Muse credential helper and GITHUB_TOKEN is unset")

LFS_MIME = "application/vnd.git-lfs+json"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # surface 3xx as HTTPError, never follow with credential

def batch(owner, repo, operation, objects):
    url = f"https://github.com/{owner}/{repo}.git/info/lfs/objects/batch"
    body = json.dumps({"operation": operation, "transfers": ["basic"],
                       "objects": [{"oid": o["oid"], "size": o["size"]} for o in objects]}).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Accept", LFS_MIME)
    req.add_header("Content-Type", LFS_MIME)
    _authorize(req)
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req, timeout=60) as resp:
            return resp.status, json.loads(read_response_body(resp).decode())
    except urllib.error.HTTPError as e:
        return e.code, {"error_body": e.read().decode(errors="replace")[:2000]}

def repo_objects(repo_dir):
    out = subprocess.run(["git", "-C", repo_dir, "lfs", "ls-files", "--long"],
                         capture_output=True, text=True, check=True).stdout
    objects = []
    for line in out.splitlines():
        oid, rest = line.split(" ", 1)
        path = rest[2:].strip()  # strip "* " / "- "
        local = os.path.join(repo_dir, ".git", "lfs", "objects", oid[:2], oid[2:4], oid)
        size = os.path.getsize(local) if os.path.exists(local) else os.path.getsize(os.path.join(repo_dir, path))
        objects.append({"oid": oid, "size": size, "path": path, "local": local})
    return objects

def put_object(href, headers, local_path, size):
    with open(local_path, "rb") as fh:
        data = fh.read()
    assert len(data) == size, f"size mismatch {local_path}"
    assert hashlib.sha256(data).hexdigest() in local_path, f"oid mismatch {local_path}"
    req = urllib.request.Request(href, data=data, method="PUT")
    for k, v in (headers or {}).items():
        # Batch-issued headers (e.g. AWS SigV4 Authorization for S3) must be
        # sent verbatim; they are server-issued signatures, not our PAT.
        req.add_header(k, v)
    req.add_header("Content-Length", str(size))
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req, timeout=600) as resp:
            return resp.status, read_response_body(resp)[:500].decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:500].decode(errors="replace")

def verify_action(href, headers):
    req = urllib.request.Request(href, data=b"", method="POST")
    for k, v in (headers or {}).items():
        req.add_header(k, v)  # server-issued verify headers, verbatim
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req, timeout=60) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["upload", "check"])
    ap.add_argument("--repo-dir", required=True)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    args = ap.parse_args()
    objects = sorted(repo_objects(args.repo_dir), key=lambda o: o["size"])
    print(f"{len(objects)} LFS objects, {sum(o['size'] for o in objects)} bytes total")
    op = "upload" if args.command == "upload" else "download"
    status, payload = batch(args.owner, args.repo, op, objects)
    print(f"batch {op}: HTTP {status}")
    if status != 200:
        print(json.dumps(payload, indent=2)); return 1
    by_oid = {o["oid"]: o for o in payload.get("objects", [])}
    results = []
    for obj in objects:
        entry = by_oid.get(obj["oid"], {})
        actions = entry.get("actions") or {}
        if entry.get("error"):
            results.append((obj["path"], f"ERROR {entry['error']}")); continue
        if args.command == "check":
            results.append((obj["path"], "present (download action offered)" if "download" in actions else "MISSING (no download action)"))
            continue
        if "upload" not in actions:
            results.append((obj["path"], "already-present")); continue
        act = actions["upload"]
        from urllib.parse import urlparse
        print(f"  upload href host: {urlparse(act['href']).hostname}, header keys: {sorted((act.get('header') or {}).keys())}")
        try:
            code, body = put_object(act["href"], act.get("header"), obj["local"], obj["size"])
        except Exception as exc:  # network-level failure: record, continue with next object
            results.append((obj["path"], f"ERROR {type(exc).__name__}: {exc}")); continue
        line = f"uploaded HTTP {code}"
        if code not in (200, 201) and body:
            line += f" body={body!r}"
        if "verify" in actions:
            v = actions["verify"]
            line += f", verify HTTP {verify_action(v['href'], v.get('header'))}"
        results.append((obj["path"], line))
    for path, line in results:
        print(f"  {path}: {line}")
    bad = [r for r in results if "ERROR" in r[1] or "MISSING" in r[1] or ("uploaded HTTP" in r[1] and not any(c in r[1] for c in ("HTTP 200", "HTTP 201")))]
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
