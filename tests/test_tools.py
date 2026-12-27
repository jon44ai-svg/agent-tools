"""Tests for scripts/ + mcp/. Stdlib only.

Run from repo root:  python3 -m unittest discover -s tests -v
Fake secrets below are assembled by concatenation so this file itself
stays clean under scripts/secret_scan.py.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import estimate  # noqa: E402
import kanban  # noqa: E402
import secret_scan  # noqa: E402


def run_cli(*args, **kwargs):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True, cwd=ROOT, **kwargs)


class SecretScanTest(unittest.TestCase):
    def test_clean_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            clean = Path(tmp) / "clean.py"
            clean.write_text("x = 1\nprint('hello')\n")
            self.assertEqual(secret_scan.scan_paths([str(clean)]), [])
            proc = run_cli("scripts/secret_scan.py", str(clean))
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_dirty_file_never_prints_value(self):
        fake = "ghp_" + "A" * 36
        with tempfile.TemporaryDirectory() as tmp:
            dirty = Path(tmp) / "dirty.txt"
            dirty.write_text(f"token = {fake}\n")
            hits = secret_scan.scan_paths([tmp])
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["pattern"], "github-token-classic")
            self.assertEqual(hits[0]["line"], 1)
            proc = run_cli("scripts/secret_scan.py", tmp)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("github-token-classic", proc.stdout)
            self.assertNotIn(fake, proc.stdout + proc.stderr)

    def test_skips_git_and_binary(self):
        fake = "AKIA" + "1" * 16
        with tempfile.TemporaryDirectory() as tmp:
            git_dir = Path(tmp) / ".git"
            git_dir.mkdir()
            (git_dir / "config").write_text(fake)
            (Path(tmp) / "blob.bin").write_bytes(b"\x00\x01" + fake.encode())
            self.assertEqual(secret_scan.scan_paths([tmp]), [])

    def test_help(self):
        proc = run_cli("scripts/secret_scan.py", "--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("usage", proc.stdout.lower())


class EstimateTest(unittest.TestCase):
    def test_predict_without_history_uses_prior(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "nope.json")
            proc = run_cli("scripts/estimate.py", "predict", "--median",
                           "60", "--class", "coding", "--history", missing)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(out["adjusted_median"], 60.0)
            self.assertEqual(out["n_history"], 0)
            self.assertLess(out["interval_80"][0], 60)
            self.assertGreater(out["interval_80"][1], 60)

    def test_record_then_predict_learns_multiplier(self):
        with tempfile.TemporaryDirectory() as tmp:
            history = str(Path(tmp) / "history.json")
            for _ in range(5):  # consistently 2x slower than predicted
                proc = run_cli("scripts/estimate.py", "record",
                               "--class", "coding", "--predicted", "10",
                               "--actual", "20", "--history", history)
                self.assertEqual(proc.returncode, 0, proc.stderr)
            out = estimate.predict(60, "coding",
                                   estimate.load_history(history))
            self.assertEqual(out["n_history"], 5)
            self.assertGreater(out["multiplier"], 1.4)
            self.assertLess(out["multiplier"], 2.0)  # prior shrinks it
            other = estimate.predict(60, "writing",
                                     estimate.load_history(history))
            self.assertEqual(other["multiplier"], 1.0)  # per-class

    def test_stats(self):
        history = [{"class": "a", "predicted": 10, "actual": 10, "ts": 0}]
        out = estimate.stats(history)
        self.assertEqual(out["total"], 1)
        self.assertEqual(out["classes"]["a"]["n"], 1)


class KanbanTest(unittest.TestCase):
    def _board(self, tmp, rows):
        path = Path(tmp) / "items.jsonl"
        path.write_text("\n".join(rows) + "\n\n")  # trailing blank line
        return str(path)

    def test_count_last_line_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._board(tmp, [
                '{"id": "s1", "status": "todo"}',
                '{"id": "s2", "status": "todo"}',
                '{"id": "s1", "status": "done"}',  # supersedes line 1
                "",
                '{"id": "s3", "status": "doing"}',
            ])
            items = kanban.load_items(path)
            out = kanban.count_by_status(items)
            self.assertEqual(out, {"total": 3, "by_status":
                                   {"doing": 1, "done": 1, "todo": 1}})
            proc = run_cli("scripts/kanban.py", "count", path)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["total"], 3)

    def test_check_refill_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            few = self._board(tmp, ['{"id": "s1", "status": "todo"}'])
            proc = run_cli("scripts/kanban.py", "check-refill", few,
                           "--threshold", "10", "--target", "100")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("refill due", proc.stdout)
            many_rows = [json.dumps({"id": f"s{i}", "status": "todo"})
                         for i in range(1, 20)]
            many = self._board(tmp, many_rows)
            proc = run_cli("scripts/kanban.py", "check-refill", many)
            self.assertEqual(proc.returncode, 0)
            self.assertIn("no refill", proc.stdout)

    def test_next_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._board(tmp, [
                '{"id": "s9", "status": "done"}',
                '{"id": "s41", "status": "todo"}',
                '{"id": "x99", "status": "todo"}',
            ])
            proc = run_cli("scripts/kanban.py", "next-id", path,
                           "--prefix", "s")
            self.assertEqual(proc.stdout.strip(), "s42")
            empty = self._board(tmp, [])
            proc = run_cli("scripts/kanban.py", "next-id", empty)
            self.assertEqual(proc.stdout.strip(), "s1")


class McpTest(unittest.TestCase):
    def _rpc(self, messages):
        proc = subprocess.run(
            [sys.executable, "mcp/agent_tools_mcp.py"],
            input="\n".join(json.dumps(m) for m in messages) + "\n",
            capture_output=True, text=True, cwd=ROOT, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [json.loads(line) for line in proc.stdout.splitlines()
                if line.strip()]

    def test_initialize_list_and_call(self):
        responses = self._rpc([
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "grill_template", "arguments": {
                 "topic": "the export feature",
                 "questions": [
                     {"question": "CSV or JSON", "default": "JSON"},
                     "Ship behind a flag?"]}}},
        ])
        # Notification gets no response: 4 replies for 5 messages.
        self.assertEqual([r["id"] for r in responses], [1, 2, 3, 4])
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"],
                         "agent-tools")
        tool_names = {t["name"]
                      for t in responses[2]["result"]["tools"]}
        self.assertEqual(tool_names, {"secret_scan", "estimate_predict",
                                      "kanban_count", "grill_template"})
        text = responses[3]["result"]["content"][0]["text"]
        self.assertIn("1. CSV or JSON? [default: JSON]", text)
        self.assertIn("2. Ship behind a flag?", text)
        self.assertFalse(responses[3]["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
