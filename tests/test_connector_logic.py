"""Logic tests for connector helpers: push_branch.py and github_lfs.py.

Stdlib only, no network: git()/request()/api() and the urllib opener are
mocked. push_branch.py keeps its decision logic inline in main() (no pure
helpers beyond git()/api()), so these tests drive main() end to end with
fakes and assert on the API calls it would have made — in particular that
the branch ref is never touched on a refusal or a SHA mismatch.
"""
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


def load(relpath, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


push_branch = load("connectors/github-pat/bin/push_branch.py", "push_branch")
github_lfs = load("connectors/github-lfs/bin/github_lfs.py", "github_lfs")

HEAD = "a" * 64
REMOTE = "b" * 64
PARENT = "c" * 64
COMMIT = HEAD
PARENT_TREE = "d" * 64
LOCAL_TREE = "e" * 64
BLOB_SHA = "f" * 64


def fake_git_factory(diff_raw):
    """git() stand-in dispatching on the subcommand push_branch uses."""
    def fake_git(repo_dir, *args, binary=False):
        if args[0] == "rev-parse" and args[1] == "main":
            return HEAD
        if args[0] == "rev-list" and "--parents" in args:
            return f"{COMMIT} {PARENT}"
        if args[0] == "rev-list":
            return COMMIT
        if args[0] == "rev-parse" and args[1] == f"{PARENT}^{{tree}}":
            return PARENT_TREE
        if args[0] == "rev-parse" and args[1] == f"{COMMIT}^{{tree}}":
            return LOCAL_TREE
        if args[0] == "diff":
            return diff_raw
        if args[0] == "cat-file":
            return b"file-content"
        if args[0] == "show":
            meta = "\0".join(["A U Thor", "a@example.invalid",
                              "2026-01-01T00:00:00+00:00", "A U Thor",
                              "a@example.invalid",
                              "2026-01-01T00:00:00+00:00",
                              "subject\n\nbody\n"])
            return (meta + "\n").encode()
        raise AssertionError(f"unexpected git call: {args}")
    return fake_git


# One modified file (100644 -> 100755) and one deleted file whose raw
# entry reports new_mode 000000, as real `git diff --raw -z` does.
DIFF_RAW = (
    f":100644 100755 {'1' * 64} {BLOB_SHA} M\0run.sh\0"
    f":100644 000000 {'2' * 64} {'0' * 64} D\0gone.txt\0"
).encode()


class PushBranchTest(unittest.TestCase):
    def run_main(self, *, remote_sha=REMOTE, ancestor_rc=0, force=False,
                 tree_sha=LOCAL_TREE, commit_sha=COMMIT, diff_raw=DIFF_RAW):
        """Drive main() with fakes; return (api_calls, result_or_exc)."""
        api_calls = []

        def fake_request(method, path, body=None):
            if path.endswith("/git/ref/heads/main"):
                return {"status": 200,
                        "body": {"object": {"sha": remote_sha}}}
            if "/git/commits/" in path and method == "GET":
                return {"status": 404, "body": {"message": "not found"}}
            raise AssertionError(f"unexpected request {method} {path}")

        def fake_api(method, path, body=None):
            api_calls.append((method, path, body))
            if path.endswith("/git/blobs"):
                return {"sha": "9" * 64}
            if path.endswith("/git/trees"):
                return {"sha": tree_sha}
            if path.endswith("/git/commits"):
                return {"sha": commit_sha}
            if "/git/refs" in path:
                return {"ref": "refs/heads/main",
                        "object": {"sha": HEAD}}
            raise AssertionError(f"unexpected api {method} {path}")

        def fake_run(cmd, **kwargs):
            # rev-parse --verify (base exists) and merge-base --is-ancestor
            rc = ancestor_rc if "merge-base" in cmd else 0
            return subprocess.CompletedProcess(cmd, rc)

        argv = ["push_branch.py", "--repo-dir", "/repo", "--owner", "o",
                "--repo", "r", "--branch", "main"]
        if force:
            argv.append("--force")
        with mock.patch.object(push_branch, "git",
                               fake_git_factory(diff_raw)), \
                mock.patch.object(push_branch, "request", fake_request), \
                mock.patch.object(push_branch, "api", fake_api), \
                mock.patch.object(push_branch.subprocess, "run", fake_run), \
                mock.patch.object(sys, "argv", argv), \
                mock.patch("sys.stdout", io.StringIO()):
            try:
                return api_calls, push_branch.main()
            except SystemExit as exc:
                return api_calls, exc

    def ref_calls(self, api_calls):
        return [c for c in api_calls if "/git/refs" in c[1]]

    def test_fast_forward_happy_path(self):
        calls, result = self.run_main()
        self.assertEqual(result, 0)
        # Blob uploaded once, tree with base_tree, commit, ref PATCH.
        self.assertEqual([c[1].rsplit("/", 1)[-1] for c in calls],
                         ["blobs", "trees", "commits", "main"])
        tree_body = calls[1][2]
        self.assertEqual(tree_body["base_tree"], PARENT_TREE)
        commit_body = calls[2][2]
        self.assertEqual(commit_body["parents"], [PARENT])
        # Exact trailing newline preserved for SHA-identical recreation.
        self.assertEqual(commit_body["message"], "subject\n\nbody\n")
        ref = self.ref_calls(calls)[0]
        self.assertEqual(ref[0], "PATCH")
        self.assertEqual(ref[2], {"sha": HEAD, "force": False})

    def test_deleted_file_entry_carries_old_mode(self):
        calls, result = self.run_main()
        self.assertEqual(result, 0)
        entries = {e["path"]: e for e in calls[1][2]["tree"]}
        # GitHub rejects mode 000000 on null-sha entries; old mode required.
        self.assertEqual(entries["gone.txt"],
                         {"path": "gone.txt", "mode": "100644",
                          "type": "blob", "sha": None})
        self.assertEqual(entries["run.sh"]["mode"], "100755")
        self.assertEqual(entries["run.sh"]["sha"], "9" * 64)

    def test_non_fast_forward_refused_ref_untouched(self):
        calls, result = self.run_main(ancestor_rc=1)
        self.assertIsInstance(result, SystemExit)
        self.assertIn("refusing non-fast-forward", str(result))
        self.assertEqual(calls, [])  # nothing uploaded, ref untouched

    def test_non_fast_forward_with_force_proceeds(self):
        calls, result = self.run_main(ancestor_rc=1, force=True)
        self.assertEqual(result, 0)
        self.assertEqual(self.ref_calls(calls)[0][2],
                         {"sha": HEAD, "force": True})

    def test_already_up_to_date(self):
        calls, result = self.run_main(remote_sha=HEAD)
        self.assertEqual(result, 0)
        self.assertEqual(calls, [])

    def test_tree_mismatch_stops_before_commit_and_ref(self):
        calls, result = self.run_main(tree_sha="0" * 64)
        self.assertIsInstance(result, SystemExit)
        self.assertIn("tree mismatch", str(result))
        self.assertIn("ref untouched", str(result))
        self.assertFalse(any(c[1].endswith("/git/commits") for c in calls))
        self.assertEqual(self.ref_calls(calls), [])

    def test_commit_sha_mismatch_stops_before_ref(self):
        calls, result = self.run_main(commit_sha="0" * 64)
        self.assertIsInstance(result, SystemExit)
        self.assertIn("commit SHA mismatch", str(result))
        self.assertEqual(self.ref_calls(calls), [])

    def test_api_error_raises_with_status(self):
        with mock.patch.object(
                push_branch, "request",
                return_value={"status": 422, "body": {"message": "bad"}}):
            with self.assertRaises(SystemExit) as ctx:
                push_branch.api("POST", "/repos/o/r/git/trees", {})
        self.assertIn("422", str(ctx.exception))


class FakeResponse:
    def __init__(self, status=200, body=b"{}"):
        self.status = status
        self._body = body

    def read(self, size=-1):
        if size is None or size < 0:
            chunk, self._body = self._body, b""
        else:
            chunk, self._body = self._body[:size], self._body[size:]
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeOpener:
    """Captures the request instead of sending it."""
    def __init__(self, response=None, error=None):
        self.response = response or FakeResponse()
        self.error = error
        self.requests = []

    def open(self, req, timeout=None):
        self.requests.append(req)
        if self.error is not None:
            raise self.error
        return self.response


class GithubLfsBatchTest(unittest.TestCase):
    def test_batch_request_building_and_auth(self):
        opener = FakeOpener(FakeResponse(200, b'{"objects": []}'))
        auth_calls = []
        objects = [{"oid": "a" * 64, "size": 3, "path": "x.bin",
                    "local": "/tmp/x"}]
        with mock.patch.object(github_lfs.urllib.request, "build_opener",
                               return_value=opener), \
                mock.patch.object(
                    github_lfs, "add_surrogate_to_request",
                    lambda req, conn, allowed_hosts:
                        auth_calls.append((conn, allowed_hosts))):
            status, payload = github_lfs.batch("owner", "repo", "upload",
                                               objects)
        self.assertEqual((status, payload), (200, {"objects": []}))
        req = opener.requests[0]
        self.assertEqual(
            req.full_url,
            "https://github.com/owner/repo.git/info/lfs/objects/batch")
        self.assertEqual(req.get_method(), "POST")
        body = json.loads(req.data)
        # Only oid+size go on the wire; local path must not leak.
        self.assertEqual(body, {"operation": "upload",
                                "transfers": ["basic"],
                                "objects": [{"oid": "a" * 64, "size": 3}]})
        self.assertEqual(req.get_header("Accept"), github_lfs.LFS_MIME)
        self.assertEqual(req.get_header("Content-type"),
                         github_lfs.LFS_MIME)
        self.assertEqual(auth_calls,
                         [("custom.github-lfs", ["github.com"])])

    def test_batch_http_error_returns_code_and_body(self):
        error = urllib.error.HTTPError(
            "https://github.com/o/r.git/info/lfs/objects/batch", 404,
            "not found", None, io.BytesIO(b"nope"))
        opener = FakeOpener(error=error)
        with mock.patch.object(github_lfs.urllib.request, "build_opener",
                               return_value=opener), \
                mock.patch.object(github_lfs, "add_surrogate_to_request",
                                  lambda *a, **k: None):
            status, payload = github_lfs.batch("o", "r", "download", [])
        self.assertEqual(status, 404)
        self.assertIn("nope", payload["error_body"])

    def test_authorize_env_fallback_and_missing(self):
        req = urllib.request.Request("https://github.com/x")
        fake = "ghp_" + "A" * 36
        with mock.patch.object(github_lfs, "add_surrogate_to_request",
                               None), \
                mock.patch.dict(os.environ, {"GITHUB_TOKEN": fake}):
            github_lfs._authorize(req)
        self.assertEqual(req.get_header("Authorization"), "Bearer " + fake)
        req2 = urllib.request.Request("https://github.com/x")
        with mock.patch.object(github_lfs, "add_surrogate_to_request",
                               None), \
                mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit):
                github_lfs._authorize(req2)


class GithubLfsPutTest(unittest.TestCase):
    def _object_file(self, tmp, data=b"lfs-bytes"):
        oid = hashlib.sha256(data).hexdigest()
        path = Path(tmp) / oid  # oid must appear in the path (asserted)
        path.write_bytes(data)
        return str(path), oid, len(data)

    def test_put_to_presigned_href_sends_no_authorization(self):
        with tempfile.TemporaryDirectory() as tmp:
            local, oid, size = self._object_file(tmp)
            opener = FakeOpener(FakeResponse(200, b""))
            with mock.patch.object(github_lfs.urllib.request,
                                   "build_opener", return_value=opener):
                status, _ = github_lfs.put_object(
                    "https://storage.example.invalid/upload?sig=abc",
                    None, local, size)
            self.assertEqual(status, 200)
            req = opener.requests[0]
            self.assertEqual(req.get_method(), "PUT")
            self.assertEqual(req.data, b"lfs-bytes")
            # The whole point: our credential never rides to the href.
            self.assertIsNone(req.get_header("Authorization"))
            self.assertEqual(req.get_header("Content-length"), str(size))

    def test_put_sends_server_issued_headers_verbatim(self):
        with tempfile.TemporaryDirectory() as tmp:
            local, oid, size = self._object_file(tmp)
            opener = FakeOpener(FakeResponse(201, b""))
            server_headers = {"Authorization": "AWS4-HMAC-SHA256 sig",
                              "x-amz-meta-oid": oid}
            with mock.patch.object(github_lfs.urllib.request,
                                   "build_opener", return_value=opener):
                status, _ = github_lfs.put_object(
                    "https://storage.example.invalid/up",
                    server_headers, local, size)
            self.assertEqual(status, 201)
            req = opener.requests[0]
            self.assertEqual(req.get_header("Authorization"),
                             "AWS4-HMAC-SHA256 sig")
            self.assertEqual(req.get_header("X-amz-meta-oid"), oid)

    def test_put_size_and_oid_mismatch_assert(self):
        with tempfile.TemporaryDirectory() as tmp:
            local, oid, size = self._object_file(tmp)
            with self.assertRaises(AssertionError):
                github_lfs.put_object("https://x.invalid/", None, local,
                                      size + 1)
            wrong = Path(tmp) / "not-the-oid"
            wrong.write_bytes(b"lfs-bytes")
            with self.assertRaises(AssertionError):
                github_lfs.put_object("https://x.invalid/", None,
                                      str(wrong), size)

    def test_verify_action_no_auth_beyond_server_headers(self):
        opener = FakeOpener(FakeResponse(200, b""))
        with mock.patch.object(github_lfs.urllib.request, "build_opener",
                               return_value=opener):
            status = github_lfs.verify_action(
                "https://storage.example.invalid/verify", None)
        self.assertEqual(status, 200)
        req = opener.requests[0]
        self.assertEqual(req.get_method(), "POST")
        self.assertIsNone(req.get_header("Authorization"))


class GithubLfsRepoObjectsTest(unittest.TestCase):
    def test_repo_objects_parsing_and_local_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            oid_cached = "ab" + "1" * 62
            oid_plain = "cd" + "2" * 62
            cached = (repo / ".git" / "lfs" / "objects" /
                      oid_cached[:2] / oid_cached[2:4] / oid_cached)
            cached.parent.mkdir(parents=True)
            cached.write_bytes(b"12345")          # size from LFS cache
            (repo / "plain.bin").write_bytes(b"1234567")  # fallback file
            ls_output = (f"{oid_cached} * dir/cached file.bin\n"
                         f"{oid_plain} - plain.bin\n")
            completed = subprocess.CompletedProcess(
                [], 0, stdout=ls_output)
            with mock.patch.object(github_lfs.subprocess, "run",
                                   return_value=completed) as run:
                objects = github_lfs.repo_objects(str(repo))
            run.assert_called_once_with(
                ["git", "-C", str(repo), "lfs", "ls-files", "--long"],
                capture_output=True, text=True, check=True)
            self.assertEqual(objects[0]["oid"], oid_cached)
            self.assertEqual(objects[0]["path"], "dir/cached file.bin")
            self.assertEqual(objects[0]["size"], 5)
            self.assertEqual(objects[0]["local"], str(cached))
            self.assertEqual(objects[1]["path"], "plain.bin")
            # Size falls back to the working file when the cache object
            # is absent, but "local" always names the cache path.
            self.assertEqual(objects[1]["size"], 7)
            self.assertEqual(
                objects[1]["local"],
                str(repo / ".git" / "lfs" / "objects" / "cd" / "22" /
                    oid_plain))

    def test_no_redirect_handler_refuses(self):
        handler = github_lfs.NoRedirect()
        self.assertIsNone(handler.redirect_request(
            None, None, 302, "found", {}, "https://elsewhere.invalid/"))


if __name__ == "__main__":
    unittest.main()
