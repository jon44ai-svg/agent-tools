#!/usr/bin/env python3
"""Push a local branch to GitHub through the Git Data API.

The stored PAT is never readable, so raw `git push` cannot work. This
recreates each local commit ahead of the base on GitHub (blobs, tree,
commit with identical author/committer/message/parents) and then creates
or fast-forwards the branch ref. In a SHA-256 repository the recreated
tree/commit SHAs should match the local ones exactly; the script verifies
that and stops before touching the ref if they do not.

Usage:
  push_branch.py --repo-dir <path> --owner <o> --repo <r> \
      --branch <branch> [--base origin/main]
"""

import argparse
import base64
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from github_pat import request


def git(repo_dir: str, *args: str, binary: bool = False):
    result = subprocess.run(
        ["git", "-C", repo_dir, *args], capture_output=True, check=True
    )
    return result.stdout if binary else result.stdout.decode().strip()


def api(method: str, path: str, body: dict | None = None) -> dict:
    result = request(method, path, body)
    if result["status"] >= 400:
        raise SystemExit(f"GitHub API {method} {path} -> {result['status']}: {result['body']}")
    return result["body"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-dir", required=True)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--base", default="origin/main")
    parser.add_argument(
        "--force", action="store_true",
        help="force-update the ref even if the remote head is not an "
             "ancestor (e.g. replacing a bootstrap commit in a repo that "
             "was empty; the Git Data API refuses to write to empty repos)",
    )
    args = parser.parse_args()

    slug = f"/repos/{args.owner}/{args.repo}"
    head = git(args.repo_dir, "rev-parse", args.branch)
    # --base none (or an unresolvable base) pushes the full history,
    # including the root commit — the empty-repository case.
    base_ok = args.base != "none" and subprocess.run(
        ["git", "-C", args.repo_dir, "rev-parse", "--verify", "-q", args.base]
    ).returncode == 0
    commits = git(
        args.repo_dir, "rev-list", "--reverse",
        f"{args.base}..{args.branch}" if base_ok else args.branch,
    ).splitlines()
    print(f"branch {args.branch} head {head[:12]} commits ahead: {len(commits)}")

    existing = request("GET", f"{slug}/git/ref/heads/{args.branch}")
    if existing["status"] == 200:
        remote_sha = existing["body"]["object"]["sha"]
        print(f"remote branch exists at {remote_sha[:12]}")
        if remote_sha == head:
            print("already up to date")
            return 0
        # Only fast-forward: remote head must be an ancestor of local head.
        ancestor = subprocess.run(
            ["git", "-C", args.repo_dir, "merge-base", "--is-ancestor", remote_sha, head]
        )
        if ancestor.returncode != 0 and not args.force:
            raise SystemExit("remote branch is not an ancestor of local head; refusing non-fast-forward")
        if ancestor.returncode == 0:
            commits = git(
                args.repo_dir, "rev-list", "--reverse", f"{remote_sha}..{args.branch}"
            ).splitlines()
            print(f"fast-forwarding with {len(commits)} new commits")
        else:
            print(f"--force: replacing remote head {remote_sha[:12]} with local history ({len(commits)} commits)")

    blob_cache: dict[str, str] = {}

    def upload_blob(local_sha: str) -> str:
        if local_sha not in blob_cache:
            content = git(args.repo_dir, "cat-file", "blob", local_sha, binary=True)
            body = api(
                "POST",
                f"{slug}/git/blobs",
                {
                    "content": base64.b64encode(content).decode(),
                    "encoding": "base64",
                },
            )
            blob_cache[local_sha] = body["sha"]
        return blob_cache[local_sha]

    for commit in commits:
        # Skip commits already on GitHub (e.g. merged main side): signed
        # GitHub merge commits carry gpgsig headers the API cannot recreate.
        existing_commit = request("GET", f"{slug}/git/commits/{commit}")
        if existing_commit["status"] == 200:
            print(f"commit {commit[:12]} already on remote, skipping")
            continue
        parents = git(
            args.repo_dir, "rev-list", "--parents", "-n", "1", commit
        ).split()[1:]
        if parents:
            parent = parents[0]
            parent_tree = git(args.repo_dir, "rev-parse", f"{parent}^{{tree}}")
        else:
            # Root commit: diff against the empty tree, no base_tree.
            parent = git(args.repo_dir, "hash-object", "-t", "tree", "/dev/null")
            parent_tree = None
        local_tree = git(args.repo_dir, "rev-parse", f"{commit}^{{tree}}")

        # Diff against first parent explicitly: diff-tree on a merge commit
        # yields no entries, and merge commits must keep all parents.
        raw = git(
            args.repo_dir,
            "diff",
            "--raw",
            "--no-renames",
            "-z",
            parent,
            commit,
            binary=True,
        )
        entries = []
        fields = raw.split(b"\0")
        i = 0
        while i < len(fields):
            meta = fields[i].decode()
            i += 1
            if not meta:
                continue
            # :<oldmode> <newmode> <oldsha> <newsha> <status>
            parts = meta.lstrip(":").split()
            old_mode, new_mode, _old_sha, new_sha, status = parts
            path = fields[i].decode()
            i += 1
            if status == "D":
                # Deletions report new_mode 000000, which GitHub rejects;
                # a null-sha entry must carry the file's previous mode.
                entries.append({"path": path, "mode": old_mode, "type": "blob", "sha": None})
            elif new_mode == "160000":
                entries.append({"path": path, "mode": new_mode, "type": "commit", "sha": new_sha})
            else:
                entries.append(
                    {
                        "path": path,
                        "mode": new_mode,
                        "type": "blob",
                        "sha": upload_blob(new_sha),
                    }
                )

        tree_body = {"tree": entries}
        if parent_tree is not None:
            tree_body["base_tree"] = parent_tree
        tree = api("POST", f"{slug}/git/trees", tree_body)
        if tree["sha"] != local_tree:
            raise SystemExit(
                f"tree mismatch for {commit[:12]}: remote {tree['sha']} != local {local_tree}; ref untouched"
            )

        # Binary: the message must keep its exact trailing newline or the
        # recreated commit SHA will not match the local one.
        meta = git(
            args.repo_dir,
            "show",
            "-s",
            "--format=%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI%x00%B",
            commit,
            binary=True,
        ).decode()
        # git show appends one newline after the format; drop exactly that.
        if meta.endswith("\n"):
            meta = meta[:-1]
        an, ae, ad, cn, ce, cd, message = meta.split("\0", 6)
        created = api(
            "POST",
            f"{slug}/git/commits",
            {
                "message": message,
                "tree": tree["sha"],
                "parents": parents,
                "author": {"name": an, "email": ae, "date": ad},
                "committer": {"name": cn, "email": ce, "date": cd},
            },
        )
        status = "match" if created["sha"] == commit else f"MISMATCH remote {created['sha']}"
        print(f"commit {commit[:12]} tree ok, sha {status}, {len(entries)} paths")
        if created["sha"] != commit:
            raise SystemExit("commit SHA mismatch; ref untouched")

    if existing["status"] == 200:
        ref = api(
            "PATCH",
            f"{slug}/git/refs/heads/{args.branch}",
            {"sha": head, "force": args.force},
        )
    else:
        ref = api(
            "POST", f"{slug}/git/refs", {"ref": f"refs/heads/{args.branch}", "sha": head}
        )
    print(json.dumps({"ref": ref["ref"], "sha": ref["object"]["sha"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
