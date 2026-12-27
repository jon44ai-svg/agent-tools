#!/usr/bin/env python3
"""Create a GitHub release and upload assets, verifying what landed.

Uses the sibling github_pat.request helper for JSON API calls
(api.github.com). Asset bytes go to the release's upload_url
(uploads.github.com) with the same auth: Muse surrogate if the credential
helper is present, else GITHUB_TOKEN from the environment. The token is
never printed. Note for Muse setups: the registered credential's allowed
hosts must include uploads.github.com for asset upload, not only
api.github.com; otherwise use GITHUB_TOKEN from your own secret store.

Safety rules baked in:
  - After an uncertain write (network error / 5xx on create or upload),
    read current state back before any retry: the first request may have
    completed.
  - Asset digests reported by the API (sha256:...) are compared with the
    local file; size is compared when no digest is reported.
  - An already-existing release for the tag is reused, and an asset whose
    name+digest already match is not re-uploaded.

Usage:
    github_release.py --owner O --repo R --tag v1.2.3 \
        --name "Release 1.2.3" --notes-file NOTES.md \
        --asset dist/app.zip --asset dist/app.apk [--draft] [--prerelease]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
try:
    from github_pat import request as _pat_request
except ImportError:  # tests inject their own request function
    _pat_request = None

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
try:
    from dynamic_credentials import add_surrogate_to_request, read_response_body
except ImportError:
    add_surrogate_to_request = None

    def read_response_body(response):
        return response.read()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise RuntimeError("redirect refused, verify the endpoint")


def build_release_body(tag: str, name: str | None, notes: str,
                       draft: bool = False, prerelease: bool = False,
                       target: str | None = None) -> dict:
    body: dict = {"tag_name": tag, "name": name or tag, "body": notes,
                  "draft": draft, "prerelease": prerelease}
    if target:
        body["target_commitish"] = target
    return body


def upload_url_for(release: dict, asset_name: str) -> str:
    """Strip the {?name,label} template from upload_url, add ?name=."""
    base = str(release["upload_url"]).split("{", 1)[0]
    return base + "?name=" + urllib.parse.quote(asset_name)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_asset(local: Path, asset: dict) -> list[str]:
    """Problems comparing a local file with the API's asset record."""
    problems = []
    if asset.get("name") != local.name:
        problems.append(f"name {asset.get('name')!r} != {local.name!r}")
    if asset.get("size") != local.stat().st_size:
        problems.append(f"size {asset.get('size')} != {local.stat().st_size}")
    reported = asset.get("digest") or ""
    if reported.startswith("sha256:"):
        if reported.removeprefix("sha256:") != sha256_of(local):
            problems.append("sha256 digest mismatch")
    return problems


def _authorize(req: urllib.request.Request) -> None:
    if add_surrogate_to_request is not None:
        add_surrogate_to_request(req, "custom.github-pat",
                                 allowed_hosts=["uploads.github.com"])
    elif os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    else:
        raise SystemExit("No Muse credential helper and GITHUB_TOKEN is unset")


def upload_bytes(url: str, local: Path) -> dict:
    """POST asset bytes to upload_url; returns {status, body} like request()."""
    data = local.read_bytes()
    content_type = (mimetypes.guess_type(local.name)[0]
                    or "application/octet-stream")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28",
                 "Content-Type": content_type,
                 "Content-Length": str(len(data)),
                 "User-Agent": "agent-tools-github-release"})
    _authorize(req)
    try:
        with urllib.request.build_opener(NoRedirect()).open(
                req, timeout=600) as response:
            return {"status": response.status,
                    "body": json.loads(read_response_body(response) or b"{}")}
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"message": raw[:500]}
        return {"status": error.code, "body": parsed}


def get_release_by_tag(request_fn, owner: str, repo: str,
                       tag: str) -> dict | None:
    result = request_fn(
        "GET", f"/repos/{owner}/{repo}/releases/tags/"
               f"{urllib.parse.quote(tag, safe='')}")
    if result["status"] == 200:
        return result["body"]
    return None


def create_or_get_release(request_fn, owner: str, repo: str,
                          body: dict) -> dict:
    """Create the release; on uncertain failure read back before retrying."""
    existing = get_release_by_tag(request_fn, owner, repo, body["tag_name"])
    if existing is not None:
        print(f"release {body['tag_name']} already exists; reusing it")
        return existing
    try:
        result = request_fn("POST", f"/repos/{owner}/{repo}/releases", body)
    except Exception:
        result = None  # uncertain: may have completed server-side
    if result is not None and result["status"] < 400:
        return result["body"]
    # Uncertain or failed write: read back before deciding to retry.
    existing = get_release_by_tag(request_fn, owner, repo, body["tag_name"])
    if existing is not None:
        print(f"release {body['tag_name']} found on read-back; reusing it")
        return existing
    if result is not None and result["status"] < 500:
        raise SystemExit(f"create release failed: {result['status']} "
                         f"{result['body']}")
    retry = request_fn("POST", f"/repos/{owner}/{repo}/releases", body)
    if retry["status"] >= 400:
        raise SystemExit(f"create release failed after read-back+retry: "
                         f"{retry['status']} {retry['body']}")
    return retry["body"]


def list_assets(request_fn, owner: str, repo: str,
                release_id: int) -> list[dict]:
    result = request_fn(
        "GET", f"/repos/{owner}/{repo}/releases/{release_id}/assets")
    if result["status"] >= 400:
        raise SystemExit(f"list assets failed: {result['status']} "
                         f"{result['body']}")
    return result["body"] if isinstance(result["body"], list) else []


def ensure_asset(request_fn, upload_fn, owner: str, repo: str,
                 release: dict, local: Path) -> dict:
    """Upload one asset unless an identical one is already there."""
    for asset in list_assets(request_fn, owner, repo, release["id"]):
        if asset.get("name") == local.name and not verify_asset(local, asset):
            print(f"asset {local.name} already uploaded and verified")
            return asset
    url = upload_url_for(release, local.name)
    try:
        result = upload_fn(url, local)
    except Exception:
        result = None  # uncertain: read back before retrying
    if result is None or result["status"] >= 400:
        for asset in list_assets(request_fn, owner, repo, release["id"]):
            if (asset.get("name") == local.name
                    and not verify_asset(local, asset)):
                print(f"asset {local.name} found verified on read-back")
                return asset
        if result is not None and result["status"] < 500:
            raise SystemExit(f"upload {local.name} failed: "
                             f"{result['status']} {result['body']}")
        result = upload_fn(url, local)
        if result["status"] >= 400:
            raise SystemExit(f"upload {local.name} failed after "
                             f"read-back+retry: {result['status']} "
                             f"{result['body']}")
    asset = result["body"]
    problems = verify_asset(local, asset)
    if problems:
        raise SystemExit(f"asset {local.name} verification failed: "
                         + "; ".join(problems))
    digest = asset.get("digest") or "(no digest reported; size verified)"
    print(f"asset {asset['name']} {asset['size']} bytes digest {digest}")
    return asset


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--name", default=None,
                        help="release title (default: the tag)")
    parser.add_argument("--notes-file", default=None,
                        help="Markdown release notes file")
    parser.add_argument("--notes", default="",
                        help="release notes text (ignored with --notes-file)")
    parser.add_argument("--asset", action="append", default=[],
                        help="asset file to upload (repeatable)")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--prerelease", action="store_true")
    parser.add_argument("--target", default=None,
                        help="target_commitish (branch or SHA)")
    args = parser.parse_args(argv)
    if _pat_request is None:
        raise SystemExit("github_pat helper not importable next to this script")
    notes = (Path(args.notes_file).read_text(encoding="utf-8")
             if args.notes_file else args.notes)
    assets = [Path(p) for p in args.asset]
    for asset in assets:
        if not asset.is_file():
            raise SystemExit(f"asset not found: {asset}")
    body = build_release_body(args.tag, args.name, notes, args.draft,
                              args.prerelease, args.target)
    release = create_or_get_release(_pat_request, args.owner, args.repo, body)
    print(f"release {args.tag}: {release.get('html_url', '(no url)')}")
    for asset in assets:
        ensure_asset(_pat_request, upload_bytes, args.owner, args.repo,
                     release, asset)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
