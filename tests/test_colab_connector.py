"""Tests for connectors/google-colab helpers. Stdlib only, no network.

Auth is mocked: the surrogate helper is replaced with a recorder, so no
credential is read and no request leaves the process.
"""
import importlib.util
import json
import os
import stat
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "connectors" / "google-colab" / "bin"


def load(name):
    spec = importlib.util.spec_from_file_location(name, BIN / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TunnelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tunnel = load("tunnel")

    def test_nbh_b64_urlsafe_no_padding(self):
        out = self.tunnel.nbh_b64("12345678-1234-5678-1234-567812345678")
        self.assertNotIn("=", out)
        self.assertNotIn("+", out)
        self.assertNotIn("/", out)
        self.assertTrue(self.tunnel.assign_url(
            "12345678-1234-5678-1234-567812345678").startswith(
                "https://colab.research.google.com/tun/m/assign?nbh="))

    def test_authorize_uses_surrogate_with_host_allowlist(self):
        calls = []
        with mock.patch.object(
                self.tunnel, "add_surrogate_to_request",
                lambda req, conn, allowed_hosts: calls.append(
                    (conn, allowed_hosts))):
            req = urllib.request.Request("https://example.invalid/")
            self.tunnel.authorize(req)
        self.assertEqual(calls, [(self.tunnel.PROVIDER,
                                  ["colab.research.google.com"])])
        self.assertIsNone(req.get_header("Authorization"))

    def test_authorize_env_fallback(self):
        with mock.patch.object(self.tunnel, "add_surrogate_to_request",
                               None), \
                mock.patch.dict(os.environ,
                                {"COLAB_ACCESS_TOKEN": "tok" + "en"}):
            req = urllib.request.Request("https://example.invalid/")
            self.tunnel.authorize(req)
        self.assertEqual(req.get_header("Authorization"), "Bearer token")

    def test_state_file_is_0600_and_roundtrips(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "state.json"
            self.tunnel.save_state({"endpoint": "x"}, path)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(self.tunnel.load_state(path),
                             {"endpoint": "x"})

    def test_list_is_read_only_by_default(self):
        rows = [{"endpoint": "e1", "accelerator": "CPU",
                 "variant": "v", "machineShape": "s"}]
        with mock.patch.object(self.tunnel, "assignments",
                               return_value=rows), \
                mock.patch.object(self.tunnel, "save_state") as save:
            self.assertEqual(self.tunnel.main(["list"]), 0)
            save.assert_not_called()
            self.assertEqual(
                self.tunnel.main(["list", "--save-state"]), 0)
            save.assert_called_once()

    def test_help_exits_zero(self):
        with self.assertRaises(SystemExit) as ctx:
            self.tunnel.main(["--help"])
        self.assertEqual(ctx.exception.code, 0)


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_mod = load("client")

    def _capture_headers(self, env):
        captured = {}

        class FakeResponse:
            status = 200
            headers = {}

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps(
                    {"jsonrpc": "2.0", "id": 1,
                     "result": {"ok": True}}).encode()

        class FakeOpener:
            def open(self, req, timeout=None):
                captured["headers"] = dict(req.header_items())
                return FakeResponse()

        # read_result needs a content type; stub it to the JSON path.
        client = self.client_mod.Client()
        client.opener = FakeOpener()
        with mock.patch.dict(os.environ, env, clear=False), \
                mock.patch.object(
                    self.client_mod, "add_surrogate_to_request",
                    lambda req, conn, allowed_hosts: captured.update(
                        conn=conn, hosts=allowed_hosts)), \
                mock.patch.object(
                    self.client_mod.Client, "read_result",
                    classmethod(lambda cls, resp, rid: {"ok": True})):
            if "COLAB_QUOTA_PROJECT" not in env:
                os.environ.pop("COLAB_QUOTA_PROJECT", None)
            client.send("tools/list", {})
        return captured

    def test_no_quota_header_by_default(self):
        captured = self._capture_headers({})
        self.assertNotIn("X-goog-user-project", captured["headers"])
        self.assertEqual(captured["hosts"],
                         ["colaboratory.googleapis.com"])

    def test_quota_header_only_when_configured(self):
        captured = self._capture_headers(
            {"COLAB_QUOTA_PROJECT": "my-project"})
        self.assertEqual(captured["headers"]["X-goog-user-project"],
                         "my-project")

    def test_decode_rejects_wrong_id_and_errors(self):
        decode = self.client_mod.Client.decode
        ok = json.dumps({"jsonrpc": "2.0", "id": 3, "result": {}})
        self.assertEqual(decode(ok, 3), {})
        self.assertIsNone(decode(ok, 4))
        err = json.dumps({"jsonrpc": "2.0", "id": 3,
                          "error": {"code": -1}})
        with self.assertRaises(self.client_mod.McpError):
            decode(err, 3)


if __name__ == "__main__":
    unittest.main()
