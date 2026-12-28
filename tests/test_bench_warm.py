"""Tests for scripts/bench_interleaved.py + warm_path_check.py and the
warm_path_check / catalog_search MCP tools. Stdlib only, no network;
benchmark variants are `python3 -c` fakes printing fixed numbers."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import bench_interleaved as bench  # noqa: E402
import warm_path_check as warm  # noqa: E402


def run_cli(*args, **kwargs):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True, cwd=ROOT, timeout=60, **kwargs)


def fake_variant(name, value):
    return {"name": name,
            "command": [sys.executable, "-c",
                        f"print('tok/s: {value}')"],
            "parse_regex": r"tok/s: (?P<value>[0-9.]+)"}


class BenchStatsTest(unittest.TestCase):
    def test_summarize_and_paired_ratios(self):
        s = bench.summarize([10.0, 20.0, 30.0])
        self.assertEqual((s["median"], s["min"], s["max"]),
                         (20.0, 10.0, 30.0))
        p = bench.paired_ratios([10.0, 20.0], [15.0, 20.0])
        self.assertEqual(p["ratios"], [1.5, 1.0])
        self.assertEqual(p["median_ratio"], 1.25)
        with self.assertRaises(ValueError):
            bench.paired_ratios([0.0], [1.0])
        with self.assertRaises(ValueError):
            bench.paired_ratios([1.0], [1.0, 2.0])

    def test_parse_value_last_match_and_errors(self):
        self.assertEqual(
            bench.parse_value("x 1.5\ny 2.5\n", bench.DEFAULT_REGEX),
            2.5)
        with self.assertRaises(bench.RunError):
            bench.parse_value("no numbers here", r"tok/s: (?P<value>\d+)")

    def test_machine_and_hypotheses_gates(self):
        self.assertEqual(bench.validate_machine(" [VM t1] "), "[VM t1]")
        for bad in (None, "", "VM t1"):
            with self.assertRaises(bench.BenchError):
                bench.validate_machine(bad)
        with self.assertRaises(bench.BenchError):
            bench.check_hypotheses(None, False)
        self.assertIsNone(bench.check_hypotheses(None, True))
        with tempfile.TemporaryDirectory() as tmp:
            note = Path(tmp) / "notes.md"
            note.write_text("# Bench\n\n## Hypotheses\n- faster\n")
            self.assertEqual(
                bench.check_hypotheses(str(note), False), str(note))
            note.write_text("# Bench\nno heading\n")
            with self.assertRaises(bench.BenchError):
                bench.check_hypotheses(str(note), False)

    def test_interleaved_order_and_warmup_discarded(self):
        calls = []

        def runner(variant, timeout):
            calls.append(variant["name"])
            return 10.0 if variant["name"] == "a" else 20.0

        variants = bench.normalize_variants(
            [fake_variant("a", 10), fake_variant("b", 20)])
        out = bench.run_bench(variants, rounds=3, warmup=2,
                              timeout=5, runner=runner)
        self.assertEqual(calls, ["a", "b"] * 5)  # warmup interleaved too
        self.assertEqual(out["order"], ["a", "b"] * 3)
        self.assertEqual(out["values"], {"a": [10.0] * 3,
                                         "b": [20.0] * 3})


class BenchCliTest(unittest.TestCase):
    def _config(self, tmp, **overrides):
        config = {"machine": "[VM t1]", "rounds": 3, "warmup": 1,
                  "variants": [fake_variant("base", 10),
                               fake_variant("new", 20)]}
        config.update(overrides)
        path = Path(tmp) / "bench.json"
        path.write_text(json.dumps(config))
        return str(path)

    def test_config_run_json_and_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_cli("scripts/bench_interleaved.py", "--config",
                           self._config(tmp), "--no-hypotheses")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("[VM t1]", proc.stdout)
            self.assertIn("2.0000x", proc.stdout)
            result = json.loads(proc.stdout[proc.stdout.index("{"):])
            self.assertEqual(result["variants"]["new"]["median"], 20.0)
            paired = result["variants"]["new"]["paired_vs_baseline"]
            self.assertEqual(paired["median_ratio"], 2.0)
            self.assertEqual(result["order"],
                             ["base", "new"] * 3)

    def test_inline_variants_with_hypotheses_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            note = Path(tmp) / "notes.md"
            note.write_text("## Hypotheses\n- new is 2x\n")
            proc = run_cli(
                "scripts/bench_interleaved.py", "--machine", "[VM t1]",
                "--rounds", "2", "--warmup", "0",
                "--hypotheses", str(note), "--json-only",
                "--variant",
                f"base={sys.executable} -c \"print(10)\"",
                "--variant",
                f"new={sys.executable} -c \"print(30)\"")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            result = json.loads(proc.stdout)
            self.assertEqual(result["hypotheses"], str(note))
            self.assertEqual(
                result["variants"]["new"]["paired_vs_baseline"]
                ["median_ratio"], 3.0)

    def test_refusals_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            # No machine label anywhere.
            proc = run_cli("scripts/bench_interleaved.py", "--config",
                           self._config(tmp, machine=None),
                           "--no-hypotheses")
            self.assertEqual(proc.returncode, 2)
            self.assertIn("machine label", proc.stderr)
            # No hypotheses and no explicit override.
            proc = run_cli("scripts/bench_interleaved.py", "--config",
                           self._config(tmp))
            self.assertEqual(proc.returncode, 2)
            self.assertIn("hypotheses", proc.stderr)

    def test_failing_variant_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = {"name": "bad",
                   "command": [sys.executable, "-c",
                               "raise SystemExit(3)"],
                   "parse_regex": bench.DEFAULT_REGEX}
            proc = run_cli("scripts/bench_interleaved.py", "--config",
                           self._config(tmp, variants=[
                               fake_variant("base", 10), bad]),
                           "--no-hypotheses")
            self.assertEqual(proc.returncode, 1)
            self.assertIn("bad", proc.stderr)


class WarmPathTest(unittest.TestCase):
    def test_warm_log(self):
        log = ("> Task :compile UP-TO-DATE\n"
               "> Task :test FROM-CACHE\n"
               "BUILD SUCCESSFUL in 2s\n")
        out = warm.classify(log)
        self.assertEqual(out["verdict"], "warm")
        self.assertEqual(out["markers"]["up_to_date"], 1)
        self.assertEqual(out["markers"]["from_cache"], 1)
        self.assertTrue(out["evidence"])

    def test_cold_log(self):
        log = ("Starting a Gradle Daemon, 1 incompatible Daemon could "
               "not be reused\n"
               "> Task :compileJava\n"
               "> Task :processResources\n"
               "cache miss for :compileJava\n")
        out = warm.classify(log)
        self.assertEqual(out["verdict"], "cold")
        self.assertEqual(out["markers"]["executed_tasks"], 2)
        self.assertEqual(out["markers"]["daemon_start"], 1)

    def test_unknown_and_mixed(self):
        self.assertEqual(warm.classify("hello world\n")["verdict"],
                         "unknown")
        mixed = ("> Task :a UP-TO-DATE\n> Task :b\n"
                 "> Task :c FROM-CACHE\n> Task :d\n")
        out = warm.classify(mixed)
        self.assertEqual(out["verdict"], "unknown")
        self.assertIn("mixed", out["reason"])

    def test_cli_stdin_and_file(self):
        proc = run_cli("scripts/warm_path_check.py", "-",
                       input="> Task :a UP-TO-DATE\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["verdict"], "warm")
        proc = run_cli("scripts/warm_path_check.py",
                       "/nonexistent/build.log")
        self.assertEqual(proc.returncode, 2)


class McpWarmCatalogTest(unittest.TestCase):
    def _rpc(self, messages):
        proc = subprocess.run(
            [sys.executable, "mcp/agent_tools_mcp.py"],
            input="\n".join(json.dumps(m) for m in messages) + "\n",
            capture_output=True, text=True, cwd=ROOT, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [json.loads(line) for line in proc.stdout.splitlines()
                if line.strip()]

    def test_warm_and_catalog_tools(self):
        responses = self._rpc([
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": "warm_path_check", "arguments": {
                 "log_text": "> Task :a FROM-CACHE\n"}}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "catalog_search", "arguments": {
                 "query": "contrast", "limit": 5}}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "catalog_search", "arguments": {
                 "query": "zzz-no-such-thing"}}},
        ])
        warm_out = json.loads(
            responses[0]["result"]["content"][0]["text"])
        self.assertEqual(warm_out["verdict"], "warm")
        catalog = json.loads(
            responses[1]["result"]["content"][0]["text"])
        self.assertGreaterEqual(catalog["count"], 1)
        self.assertLessEqual(len(catalog["items"]), 5)
        for item in catalog["items"]:
            self.assertEqual(set(item),
                             {"name", "kind", "path", "description"})
        empty = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertEqual(empty["count"], 0)


if __name__ == "__main__":
    unittest.main()
