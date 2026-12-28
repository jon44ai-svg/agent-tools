import importlib.util
import pathlib
import unittest

PATH = (
    pathlib.Path(__file__).resolve().parents[1]
    / "connectors"
    / "lean-context"
    / "bin"
    / "lean.py"
)
spec = importlib.util.spec_from_file_location("lean", PATH)
lean = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lean)


class LeanHelperTest(unittest.TestCase):
    def test_no_args_is_usage_error(self):
        self.assertEqual(lean.main([]), 2)

    def test_unknown_command_is_usage_error(self):
        self.assertEqual(lean.main(["nope"]), 2)

    def test_search_needs_dir_and_query(self):
        self.assertEqual(lean.main(["search", "/tmp"]), 2)

    def test_offline_env_baked_in(self):
        self.assertEqual(lean.ENV["HF_HUB_OFFLINE"], "1")
        self.assertTrue(lean.ENV["FASTEMBED_CACHE_DIR"].endswith("octocode/fastembed"))


if __name__ == "__main__":
    unittest.main()
