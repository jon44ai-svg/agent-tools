"""Unit tests for connectors/gh-mcp/bin/gh_mcp.py (no network, no server)."""

import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

HELPER = (
    Path(__file__).resolve().parent.parent
    / "connectors" / "gh-mcp" / "bin" / "gh_mcp.py"
)
spec = importlib.util.spec_from_file_location("gh_mcp", HELPER)
gh_mcp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gh_mcp)


class ChildEnvTest(unittest.TestCase):
    def test_strips_credentials_and_observability(self):
        env = {
            "GH_MCP_NO_AUTH": "1",
            "GITHUB_PAT": "x",
            "GITHUB_TOKEN": "x",
            "GH_MCP_BEARER_TOKEN": "x",
            "OPENOBSERVE_URL": "https://example.invalid",
            "OPENOBSERVE_ORG": "x",
            "OPENOBSERVE_AUTH_TOKEN": "x",
            "KEEP_ME": "1",
        }
        with tempfile.TemporaryDirectory() as tmp:
            env["GH_MCP_DATA_DIR"] = tmp
            with mock.patch.dict(os.environ, env, clear=True):
                child = gh_mcp.child_env()
        for name in gh_mcp.STRIP_ENV:
            self.assertNotIn(name, child)
        self.assertEqual(child["KEEP_ME"], "1")

    def test_no_proxy_drops_ipv6_entries_keeps_hosts(self):
        env = {"GH_MCP_NO_AUTH": "1", "NO_PROXY": "localhost,127.0.0.1,::1,[::1],example.com",
               "no_proxy": "::1,[fd00::1]"}
        with tempfile.TemporaryDirectory() as tmp:
            env["GH_MCP_DATA_DIR"] = tmp
            with mock.patch.dict(os.environ, env, clear=True):
                child = gh_mcp.child_env()
        self.assertEqual(child["NO_PROXY"], "localhost,127.0.0.1,example.com")
        self.assertEqual(child["no_proxy"], "localhost,127.0.0.1")


class SurrogateTest(unittest.TestCase):
    def test_surrogate_injected_as_github_pat(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GH_MCP_DATA_DIR": tmp, "GITHUB_PAT": "raw-must-not-pass"}
            with mock.patch.dict(os.environ, env, clear=True), \
                    mock.patch.object(
                        gh_mcp, "auth_surrogate",
                        return_value=("hsurr:test", "custom.github-pat")):
                child = gh_mcp.child_env()
        self.assertEqual(child["GITHUB_PAT"], "hsurr:test")

    def test_no_auth_env_disables_surrogate(self):
        with mock.patch.dict(os.environ, {"GH_MCP_NO_AUTH": "1"}, clear=True):
            self.assertEqual(gh_mcp.auth_surrogate(), (None, None))


class AllowlistTest(unittest.TestCase):
    def test_only_read_only_github_tools_allowed(self):
        self.assertIn("search_repositories", gh_mcp.ALLOWED_TOOLS)
        for graph_tool in ("graph_build", "graph_query", "graph_list"):
            self.assertNotIn(graph_tool, gh_mcp.ALLOWED_TOOLS)
        self.assertEqual(len(gh_mcp.ALLOWED_TOOLS), 9)

    def test_pin_is_a_full_commit(self):
        self.assertRegex(gh_mcp.PINNED, r"@[0-9a-f]{40}$")


class ServerCommandTest(unittest.TestCase):
    def test_env_override_wins(self):
        with mock.patch.dict(os.environ, {"GH_MCP_BIN": "/opt/gh-mcp"}, clear=True):
            self.assertEqual(gh_mcp.server_command(), ["/opt/gh-mcp"])


if __name__ == "__main__":
    unittest.main()
