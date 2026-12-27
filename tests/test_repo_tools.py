"""Tests for build_catalog, install, validate_repo, github_release.

Stdlib only. Fixture trees are built in temp dirs; github_release is
tested with a mocked request() — no network, no token.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


build_catalog = load("build_catalog", ROOT / "scripts" / "build_catalog.py")
install = load("install", ROOT / "scripts" / "install.py")
validate_repo = load("validate_repo", ROOT / "scripts" / "validate_repo.py")
github_release = load(
    "github_release",
    ROOT / "connectors" / "github-pat" / "bin" / "github_release.py")


def make_fixture(root: Path) -> None:
    (root / "skills" / "demo-skill").mkdir(parents=True)
    (root / "skills" / "demo-skill" / "SKILL.md").write_text(
        '---\nname: demo-skill\ndescription: "Use for demos"\n---\n\n# Demo\n')
    (root / "connectors" / "demo-conn").mkdir(parents=True)
    (root / "connectors" / "demo-conn" / "CONNECTOR.md").write_text(
        "# Demo connector\n\nConnects to the demo API.\n")
    (root / "scripts").mkdir()
    (root / "scripts" / "demo_tool.py").write_text(
        '#!/usr/bin/env python3\n"""Demo tool. Stdlib only."""\n')
    (root / "docs" / "research").mkdir(parents=True)
    (root / "docs" / "guide.md").write_text("# Guide\n\nHow to guide.\n")
    (root / "docs" / "research" / "snap.md").write_text(
        "# Snapshot\n\nDated findings.\n")
    (root / "templates").mkdir()
    (root / "templates" / "THING.md").write_text("# Thing\n\nFill me in.\n")
    (root / "artifacts").mkdir()
    (root / "artifacts" / "widget.html").write_text(
        "<html><head><title>Widget</title></head><body>hi</body></html>\n")
    (root / "mcp").mkdir()
    (root / "mcp" / "agent_tools_mcp.py").write_text(
        'TOOLS = [\n'
        '    {"name": "demo_tool", "description": "Does demo "\n'
        '     "things.", "inputSchema": {}},\n'
        '    _tool("helper_tool", "Helper form " "description.", {}),\n'
        ']\n'
        'serverInfo = {"name": "not-a-tool"}\n')
    (root / "README.md").write_text(
        "# Fixture\n\n1 agent skills inside. See [guide](docs/guide.md).\n")
    (root / "skills" / "README.md").write_text(
        "# Skills\n\n| Skill | When |\n|---|---|\n"
        "| [demo-skill](demo-skill/SKILL.md) | demos |\n")


class BuildCatalogTests(unittest.TestCase):
    def test_fixture_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_fixture(root)
            catalog = build_catalog.build_catalog(root)
            by_kind = {}
            for item in catalog["items"]:
                by_kind.setdefault(item["kind"], []).append(item)
                self.assertEqual(
                    set(item),
                    {"name", "kind", "path", "description", "install"})
            self.assertEqual([i["name"] for i in by_kind["skill"]],
                             ["demo-skill"])
            self.assertEqual(by_kind["skill"][0]["description"],
                             "Use for demos")
            self.assertEqual([i["name"] for i in by_kind["connector"]],
                             ["demo-conn"])
            self.assertIn("demo_tool", [i["name"] for i in by_kind["script"]])
            self.assertEqual(sorted(i["name"] for i in by_kind["mcp-tool"]),
                             ["demo_tool", "helper_tool"])
            # serverInfo name excluded; both dict and _tool() forms parsed
            descriptions = {i["name"]: i["description"]
                            for i in by_kind["mcp-tool"]}
            self.assertEqual(descriptions["demo_tool"], "Does demo things.")
            self.assertEqual(descriptions["helper_tool"],
                             "Helper form description.")
            self.assertEqual(sorted(i["name"] for i in by_kind["doc"]),
                             ["guide", "snap"])
            self.assertEqual([i["name"] for i in by_kind["template"]],
                             ["THING"])
            self.assertEqual(by_kind["artifact"][0]["description"], "Widget")
            keys = [(i["kind"], i["name"], i["path"])
                    for i in catalog["items"]]
            self.assertEqual(keys, sorted(keys))  # deterministic order

    def test_check_stale_then_fresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_fixture(root)
            self.assertTrue(build_catalog.check(root))  # missing files
            self.assertEqual(build_catalog.main(["--root", str(root)]), 0)
            self.assertEqual(build_catalog.check(root), [])
            self.assertEqual(
                build_catalog.main(["--root", str(root), "--check"]), 0)
            (root / "catalog.json").write_text("{}\n")
            self.assertEqual(
                build_catalog.main(["--root", str(root), "--check"]), 1)
            llms = (root / "llms.txt").read_text()
            self.assertIn("[demo-skill](skills/demo-skill/SKILL.md)", llms)
            json.loads(build_catalog.render_catalog_json(
                build_catalog.build_catalog(root)))


class InstallTests(unittest.TestCase):
    def test_muse_plan_and_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, dest = Path(tmp) / "repo", Path(tmp) / "dest"
            make_fixture(root)
            copies = install.plan(root, "muse", ["demo-skill"],
                                  ["demo-conn"], dest)
            self.assertEqual(
                copies,
                [(root / "skills" / "demo-skill",
                  dest / "custom-skills" / "demo-skill"),
                 (root / "connectors" / "demo-conn",
                  dest / "custom-connectors" / "custom.demo-conn")])
            rc = install.run(root, "muse", "all", "all", dest,
                             apply=False, force=False)
            self.assertEqual(rc, 0)
            self.assertFalse(dest.exists())  # dry-run copies nothing

    def test_apply_never_overwrites_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, dest = Path(tmp) / "repo", Path(tmp) / "dest"
            make_fixture(root)
            self.assertEqual(
                install.run(root, "claude-code", "all", "none", dest,
                            apply=True, force=False), 0)
            installed = dest / ".claude" / "skills" / "demo-skill" / "SKILL.md"
            self.assertTrue(installed.is_file())
            installed.write_text("local edit")
            self.assertEqual(
                install.run(root, "claude-code", "all", "none", dest,
                            apply=True, force=False), 1)  # conflict, kept
            self.assertEqual(installed.read_text(), "local edit")
            self.assertEqual(
                install.run(root, "claude-code", "all", "none", dest,
                            apply=True, force=True), 0)
            self.assertIn("demo-skill", installed.read_text())

    def test_generic_and_unknown_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_fixture(root)
            lines = install.generic_instructions(root, ["demo-skill"])
            self.assertTrue(any("demo-skill" in line for line in lines))
            with self.assertRaises(SystemExit):
                install.select("nope", ["demo-skill"], "skills")


class ValidateRepoTests(unittest.TestCase):
    def test_fixture_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_fixture(root)
            # validate_repo loads build_catalog from the fixture root
            (root / "scripts" / "build_catalog.py").write_text(
                (ROOT / "scripts" / "build_catalog.py").read_text())
            build_catalog.main(["--root", str(root)])
            self.assertEqual(validate_repo.validate(root), [])

    def test_broken_link_frontmatter_artifact_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_fixture(root)
            (root / "README.md").write_text(
                "# Fixture\n\n9 agent skills. [gone](docs/nope.md)\n")
            (root / "skills" / "demo-skill" / "SKILL.md").write_text(
                "---\nname: other-name\n---\n\n# Demo\n")
            (root / "artifacts" / "widget.html").write_text(
                '<script src="https://cdn.example.com/x.js"></script>\n')
            findings = "\n".join(
                validate_repo.check_links(root)
                + validate_repo.check_frontmatter(root)
                + validate_repo.check_artifacts(root)
                + validate_repo.check_readme_counts(root))
            self.assertIn("broken link", findings)
            self.assertIn("frontmatter name", findings)
            self.assertIn("missing description", findings)
            self.assertIn("external URL", findings)
            self.assertIn("9 agent skills", findings)

    def test_fenced_links_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text(
                "# A\n\n```\n[example](missing.md)\n```\n\n"
                "[real](https://example.com) and [anchor](#top)\n")
            self.assertEqual(validate_repo.check_links(root), [])


class GithubReleaseTests(unittest.TestCase):
    def test_body_and_upload_url(self):
        body = github_release.build_release_body(
            "v1", None, "notes", draft=True)
        self.assertEqual(body, {"tag_name": "v1", "name": "v1",
                                "body": "notes", "draft": True,
                                "prerelease": False})
        release = {"upload_url":
                   "https://uploads.github.com/repos/o/r/releases/1/assets"
                   "{?name,label}"}
        self.assertEqual(
            github_release.upload_url_for(release, "my app.zip"),
            "https://uploads.github.com/repos/o/r/releases/1/assets"
            "?name=my%20app.zip")

    def test_create_readback_before_retry(self):
        calls = []

        def fake_request(method, path, body=None):
            calls.append((method, path))
            if method == "GET" and len(calls) == 1:
                return {"status": 404, "body": {}}
            if method == "POST":
                raise ConnectionError("uncertain write")
            return {"status": 200,
                    "body": {"id": 7, "tag_name": "v1",
                             "upload_url": "https://uploads.example/x{?name}"}}

        release = github_release.create_or_get_release(
            fake_request, "o", "r",
            github_release.build_release_body("v1", "V1", "n"))
        self.assertEqual(release["id"], 7)
        # GET (absent) -> POST (uncertain) -> GET read-back; no second POST
        self.assertEqual([c[0] for c in calls], ["GET", "POST", "GET"])

    def test_existing_release_reused_and_asset_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            asset = Path(tmp) / "app.zip"
            asset.write_bytes(b"payload")
            digest = hashlib.sha256(b"payload").hexdigest()
            release = {"id": 7, "tag_name": "v1",
                       "upload_url": "https://uploads.example/x{?name,label}"}
            uploads = []

            def fake_request(method, path, body=None):
                if path.endswith("/assets"):
                    return {"status": 200, "body": [
                        {"name": "app.zip", "size": 7,
                         "digest": f"sha256:{digest}"}]}
                return {"status": 200, "body": release}

            def fake_upload(url, local):
                uploads.append(url)
                return {"status": 201, "body": {}}

            got = github_release.create_or_get_release(
                fake_request, "o", "r",
                github_release.build_release_body("v1", "V1", "n"))
            self.assertEqual(got["id"], 7)
            result = github_release.ensure_asset(
                fake_request, fake_upload, "o", "r", release, asset)
            self.assertEqual(result["digest"], f"sha256:{digest}")
            self.assertEqual(uploads, [])  # identical asset not re-uploaded

    def test_verify_asset_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            asset = Path(tmp) / "a.bin"
            asset.write_bytes(b"1234")
            problems = github_release.verify_asset(
                asset, {"name": "a.bin", "size": 9,
                        "digest": "sha256:" + "0" * 64})
            self.assertEqual(len(problems), 2)


if __name__ == "__main__":
    unittest.main()
