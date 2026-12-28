"""Tests for scripts/wait_for.py. Stdlib only.

Run from repo root:  python3 -m unittest discover -s tests -v
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import wait_for  # noqa: E402


def run_cli(*args):
    return subprocess.run([sys.executable, "scripts/wait_for.py", *args],
                          capture_output=True, text=True, cwd=ROOT)


class WaitLoopTest(unittest.TestCase):
    def test_immediate_success_checks_once(self):
        met, elapsed, checks = wait_for.wait_loop(
            lambda: True, timeout=10, interval=1,
            clock=lambda: 0.0, sleep=lambda s: None)
        self.assertTrue(met)
        self.assertEqual(checks, 1)
        self.assertEqual(elapsed, 0.0)

    def test_success_after_retries_with_fake_clock(self):
        now = [0.0]
        outcomes = iter([False, False, True])
        met, elapsed, checks = wait_for.wait_loop(
            lambda: next(outcomes), timeout=30, interval=5,
            clock=lambda: now[0],
            sleep=lambda s: now.__setitem__(0, now[0] + s))
        self.assertTrue(met)
        self.assertEqual((elapsed, checks), (10.0, 3))

    def test_timeout_at_deadline(self):
        now = [0.0]
        met, elapsed, checks = wait_for.wait_loop(
            lambda: False, timeout=12, interval=5,
            clock=lambda: now[0],
            sleep=lambda s: now.__setitem__(0, now[0] + s))
        self.assertFalse(met)
        self.assertEqual(elapsed, 12.0)
        self.assertEqual(checks, 4)  # t=0,5,10,12 (final at deadline)


class CliTest(unittest.TestCase):
    def test_file_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "flag"
            target.touch()
            proc = run_cli("file", str(target), "--timeout", "1")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("met after", proc.stdout)

    def test_file_timeout_exit_124(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_cli("file", str(Path(tmp) / "absent"),
                           "--timeout", "0.12", "--interval", "0.05")
            self.assertEqual(proc.returncode, 124, proc.stdout + proc.stderr)
            self.assertIn("timeout after", proc.stdout)

    def test_cmd_success_and_failure(self):
        proc = run_cli("cmd", "--timeout", "1", "--",
                       sys.executable, "-c", "raise SystemExit(0)")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        proc = run_cli("cmd", "--timeout", "0.12", "--interval", "0.05",
                       "--", sys.executable, "-c", "raise SystemExit(1)")
        self.assertEqual(proc.returncode, 124, proc.stdout + proc.stderr)

    def test_shell_condition(self):
        proc = run_cli("shell", "test 1 -eq 1", "--timeout", "1")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_bad_interval_is_usage_error(self):
        proc = run_cli("file", "x", "--interval", "0")
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
