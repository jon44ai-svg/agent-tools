"""Tests for scripts/contrast.py. Stdlib only.

Run from repo root:  python3 -m unittest discover -s tests -v
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import contrast  # noqa: E402


def run_cli(*args):
    return subprocess.run([sys.executable, "scripts/contrast.py", *args],
                          capture_output=True, text=True, cwd=ROOT,
                          timeout=30)


class ContrastMathTest(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(contrast.contrast_ratio("#000000", "#ffffff"),
                               21.0, places=6)
        # Order does not matter.
        self.assertAlmostEqual(contrast.contrast_ratio("#ffffff", "#000000"),
                               21.0, places=6)

    def test_same_color_is_1(self):
        self.assertAlmostEqual(contrast.contrast_ratio("#3a7bd5", "#3a7bd5"),
                               1.0, places=9)

    def test_luminance_endpoints(self):
        self.assertEqual(contrast.relative_luminance("#000"), 0.0)
        self.assertAlmostEqual(contrast.relative_luminance("#fff"), 1.0)

    def test_known_gray_pair_straddles_aa(self):
        # Canonical WCAG boundary grays on white.
        passing = contrast.assess("#767676", "#ffffff")
        self.assertAlmostEqual(passing["ratio"], 4.54, places=2)
        self.assertTrue(passing["aa_normal"])
        failing = contrast.assess("#777777", "#ffffff")
        self.assertAlmostEqual(failing["ratio"], 4.48, places=2)
        self.assertFalse(failing["aa_normal"])
        self.assertTrue(failing["aa_large"])  # still fine for large text
        self.assertFalse(failing["aaa_normal"])
        self.assertFalse(failing["aaa_large"])

    def test_short_hex_and_optional_hash(self):
        self.assertEqual(contrast.parse_hex("#abc"), (0xAA, 0xBB, 0xCC))
        self.assertEqual(contrast.parse_hex("AABBCC"), (0xAA, 0xBB, 0xCC))
        self.assertEqual(contrast.parse_hex(" #0f0 "), (0, 255, 0))
        self.assertEqual(contrast.normalize_hex("#ABC"), "#aabbcc")
        self.assertAlmostEqual(contrast.contrast_ratio("000", "fff"), 21.0)

    def test_invalid_input_raises(self):
        for bad in ("", "#", "#12", "#1234", "#12345", "#1234567",
                    "#gggggg", "red", "rgb(0,0,0)", None, 0xFF0000):
            with self.assertRaises(ValueError, msg=repr(bad)):
                contrast.parse_hex(bad)
        with self.assertRaises(ValueError):
            contrast.assess("#000", "not-a-color")
        with self.assertRaises(ValueError):
            contrast.normalize_level("A")

    def test_levels(self):
        result = contrast.assess("#767676", "#ffffff")  # ~4.54
        self.assertTrue(contrast.passes_level(result, "AA"))
        self.assertTrue(contrast.passes_level(result, "aa-large"))
        self.assertTrue(contrast.passes_level(result, "AAA-large"))
        self.assertFalse(contrast.passes_level(result, "AAA"))
        self.assertEqual(contrast.normalize_level("aaa"), "AAA")


class ContrastCliTest(unittest.TestCase):
    def test_table_pass_and_fail_exit_codes(self):
        proc = run_cli("#000", "#fff", "#767676", "ffffff")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("21.00:1", proc.stdout)
        self.assertIn("2/2 pair(s) pass AA", proc.stderr)

        proc = run_cli("#777777", "#ffffff")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("FAIL", proc.stdout)

        # Same pair passes at AA-large, fails at AAA.
        proc = run_cli("--level", "AA-large", "#777777", "#ffffff")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        proc = run_cli("--level", "AAA", "#767676", "#ffffff")
        self.assertEqual(proc.returncode, 1)

    def test_json_input_and_json_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pairs.json"
            path.write_text(json.dumps([
                {"name": "body text", "fg": "#111111", "bg": "#ffffff"},
                {"fg": "#777777", "bg": "#ffffff"},
            ]))
            proc = run_cli("--json", str(path), "--json-out")
            self.assertEqual(proc.returncode, 1)  # second pair fails AA
            out = json.loads(proc.stdout)
            self.assertEqual(out["level"], "AA")
            self.assertFalse(out["all_pass"])
            self.assertEqual(out["pairs"][0]["name"], "body text")
            self.assertTrue(out["pairs"][0]["passes_level"])
            self.assertFalse(out["pairs"][1]["aa_normal"])
            # Table mode shows the name.
            proc = run_cli("--json", str(path))
            self.assertIn("body text", proc.stdout)

    def test_usage_errors_exit_2(self):
        self.assertEqual(run_cli("#000").returncode, 2)  # odd pair count
        self.assertEqual(run_cli().returncode, 2)        # no pairs
        self.assertEqual(run_cli("#zzz", "#fff").returncode, 2)
        self.assertEqual(run_cli("--level", "A", "#000", "#fff").returncode,
                         2)
        self.assertEqual(run_cli("--json", "/nonexistent/pairs.json")
                         .returncode, 2)

    def test_help(self):
        proc = run_cli("--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("usage", proc.stdout.lower())
        self.assertIn("--level", proc.stdout)


if __name__ == "__main__":
    unittest.main()
