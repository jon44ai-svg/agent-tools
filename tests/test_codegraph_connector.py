import importlib.util
import os
import pathlib
import stat
import tempfile
import unittest

PATH = (
    pathlib.Path(__file__).resolve().parents[1]
    / "connectors"
    / "codegraph"
    / "bin"
    / "codegraph.py"
)
spec = importlib.util.spec_from_file_location("codegraph_helper", PATH)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


class CodegraphHelperTest(unittest.TestCase):
    def test_telemetry_forced_off_over_caller_env(self):
        env = helper.child_env({"CODEGRAPH_TELEMETRY": "1", "KEEP": "yes"})
        self.assertEqual(env["CODEGRAPH_TELEMETRY"], "0")
        self.assertEqual(env["KEEP"], "yes")

    def test_no_args_is_usage_error(self):
        self.assertEqual(helper.main([]), 2)

    def test_missing_binary_is_127(self):
        env = {"PATH": "/nonexistent"}
        self.assertEqual(helper.main(["status"], env=env), 127)

    def test_resolution_precedence(self):
        self.assertEqual(
            helper.resolve_command({"CODEGRAPH_BIN": "/x/codegraph"}),
            ["/x/codegraph"],
        )
        self.assertEqual(
            helper.resolve_command(
                {"CODEGRAPH_DIST_JS": "/x/dist/bin/codegraph.js"}
            ),
            ["node", "/x/dist/bin/codegraph.js"],
        )

    def test_main_passes_args_and_forced_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = pathlib.Path(tmp) / "codegraph"
            fake.write_text(
                "#!/bin/sh\n"
                'echo "args:$* telemetry:$CODEGRAPH_TELEMETRY"\n'
            )
            fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
            env = {
                "CODEGRAPH_BIN": str(fake),
                "CODEGRAPH_TELEMETRY": "1",
                "PATH": os.environ.get("PATH", ""),
            }
            self.assertEqual(helper.main(["status", tmp], env=env), 0)


if __name__ == "__main__":
    unittest.main()
