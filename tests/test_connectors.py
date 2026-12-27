"""Regression tests for connector auth helpers. Stdlib only.

The Muse surrogate path must call add_surrogate_to_request exactly once
with the connector id and an allowed-hosts list. A previous version called
_authorize() recursively, which would have recursed until RecursionError
on first live use; these tests pin the correct call.
"""
import importlib.util
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(relpath, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AuthorizeTest(unittest.TestCase):
    def _check(self, relpath, name, connector, hosts):
        module = load(relpath, name)
        calls = []
        module.add_surrogate_to_request = (
            lambda req, conn, allowed_hosts: calls.append((conn, allowed_hosts)))
        req = urllib.request.Request("https://example.invalid/")
        module._authorize(req)
        self.assertEqual(calls, [(connector, hosts)])
        self.assertIsNone(req.get_header("Authorization"))

    def test_github_pat_authorize(self):
        self._check("connectors/github-pat/bin/github_pat.py", "github_pat",
                    "custom.github-pat", ["api.github.com"])

    def test_github_lfs_authorize(self):
        self._check("connectors/github-lfs/bin/github_lfs.py", "github_lfs",
                    "custom.github-lfs", ["github.com"])


if __name__ == "__main__":
    unittest.main()
