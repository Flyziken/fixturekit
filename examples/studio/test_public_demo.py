"""Keep the recorded synthetic public demo consistent with the offline viewer."""
from html.parser import HTMLParser
import json
import io
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
from pathlib import Path
import tempfile
import unittest

from examples.studio.collect_reports import SCOPES, collect
from examples.studio import collect_reports

ROOT = Path(__file__).resolve().parents[2] / "docs" / "studio-demo"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.remote_assets = []
        self.code_regions = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "pre":
            self.code_regions.append(attrs)
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "script" or "src" in attrs or "srcset" in attrs:
            self.remote_assets.append(tag)


class PublicDemoTests(unittest.TestCase):
    def test_public_documentation_index_version(self):
        page = (ROOT.parent / "index.html").read_text(encoding="utf-8")
        index = (ROOT.parent / "llms.txt").read_text(encoding="utf-8")
        # Published version, deliberately separate from an unreleased pyproject version.
        published = "0.1.0a10"
        self.assertEqual(index, (ROOT.parent.parent / "llms.txt").read_text(encoding="utf-8"))
        self.assertIn(f'"softwareVersion": "{published}"', page)
        self.assertIn(f"pip install iot-fixturekit=={published}", page)
        for link in (f"https://pypi.org/project/iot-fixturekit/{published}/",
                     f"https://github.com/FlyzDev/fixturekit/releases/tag/v{published}"):
            self.assertIn(link, page)
            self.assertIn(link, index)
        self.assertIn("Published alpha 10", index)
        self.assertNotIn("0.1.0a7", index)
        self.assertIn("downloads/fixturekit-mixed-starter-a9.zip", index)
        self.assertIn("downloads/fixturekit-mixed-starter-a9.zip", page)
        self.assertIn("downloads/fixturekit-response-replay-a9.zip", page)
        self.assertIn("QUICKSTART.md#project-a-synthetic-response-without-cloning", page)
        self.assertIn('id="choose-workflow"', page)
        self.assertIn("downloads/fixturekit-mixed-starter-a8.zip", page)
        self.assertIn("downloads/fixturekit-switch-replay-a8.zip", index)
        self.assertIn("downloads/fixturekit-switch-replay-a8.zip", page)
        self.assertTrue((ROOT.parent / "downloads/fixturekit-switch-replay-a8.zip").is_file())

    def test_landing_command_regions_are_explicitly_focusable(self):
        for path in (ROOT.parent / "index.html",
                     ROOT.parent / "tuya-contributor" / "index.html"):
            with self.subTest(page=path.name, parent=path.parent.name):
                page = path.read_text(encoding="utf-8")
                parser = Links()
                parser.feed(page)
                expected_labels = ({"Package installation command", "Fixture audit command",
                                    "Passing example output", "Intentional mismatch output"}
                                   if path.parent == ROOT.parent else None)
                labels = [r.get("aria-label") for r in parser.code_regions]
                self.assertEqual(len(labels), 4 if expected_labels is not None else 2)
                self.assertTrue(all(labels))
                self.assertEqual(len(set(labels)), len(labels))
                if expected_labels is not None:
                    self.assertEqual(set(labels), expected_labels)
                self.assertTrue(all(r.get("tabindex") == "0" and
                                    r.get("role") == "region"
                                    for r in parser.code_regions))
                self.assertIn("pre:focus-visible", page)
                self.assertIn("outline-color:Highlight", page)
                self.assertIn("border:2px solid LinkText", page)

    def test_exact_recorded_collection(self):
        names = [identity + ".json" for identity in SCOPES["all"]]
        expected = set(names + ["dashboard.html", "manifest.json", "index.html"])
        self.assertEqual({p.name for p in ROOT.iterdir()}, expected)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "collection"
            manifest = collect([ROOT / name for name in names], target)
            self.assertEqual(manifest["totals"],
                             {"tests": 36, "passed": 36, "failed": 0, "skipped": 0})
            for file in target.iterdir():
                self.assertEqual(file.read_bytes(), (ROOT / file.name).read_bytes())

    def test_demo_navigation_and_snapshot_disclosure(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        parser = Links()
        parser.feed(page)
        self.assertFalse(parser.remote_assets)
        self.assertEqual(len(parser.code_regions), 2)
        self.assertEqual(len({r.get("aria-label") for r in parser.code_regions}), 2)
        self.assertTrue(all(r.get("tabindex") == "0" and r.get("role") == "region"
                            and r.get("aria-label") for r in parser.code_regions))
        self.assertIn("pre:focus-visible", page)
        self.assertIn("@media print", page)
        for name in ("dashboard.html", "manifest.json", "cosa.json", "kasa-energy.json",
                     "climate-recovery.json", "climate-frozen.json"):
            self.assertIn(name, parser.links)
            self.assertTrue((ROOT / name).is_file())
        self.assertIn("recorded on December 2, 2026", page)
        self.assertIn("46889873850", page)
        self.assertIn("43917a0", page)
        self.assertIn("36/36", page)
        self.assertIn("studio-demo/", (ROOT.parent / "index.html").read_text())

    def test_demo_cli_all_and_subsets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for scope, count in (("all", 36), ("climate", 12), ("consumers", 24)):
                output = root / scope
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(collect_reports.main(["--demo", "--scope", scope,
                                     "--output-dir", str(output)]), 0)
                self.assertEqual(json.loads(stdout.getvalue())["status"], "pass")
                manifest = json.loads((output / "manifest.json").read_text())
                self.assertEqual(manifest["totals"]["passed"], count)
                if scope == "all":
                    for file in output.iterdir():
                        self.assertEqual(file.read_bytes(), (ROOT / file.name).read_bytes())

    def test_demo_refuses_report_paths_and_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                collect_reports.main(["--demo", "--output-dir", str(root / "new"),
                                      str(ROOT / "cosa.json")])
            self.assertEqual(error.exception.code, 2)
            self.assertFalse((root / "new").exists())
            with redirect_stderr(io.StringIO()):
                self.assertEqual(collect_reports.main(["--demo", "--output-dir", str(root)]), 2)
            self.assertEqual(list(root.iterdir()), [])

    def test_missing_demo_is_not_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(collect_reports, "DEMO", root / "missing"), \
                    redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()):
                self.assertEqual(collect_reports.main(["--demo", "--output-dir", str(root / "new")]), 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse((root / "new").exists())


    def test_demo_network_scope_is_explicitly_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stderr(io.StringIO()):
            target = Path(tmp) / "network"
            with self.assertRaises(SystemExit) as caught:
                collect_reports.main(["--demo", "--scope", "network", "--output-dir", str(target)])
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse(target.exists())

    def test_extended_recorded_collection_and_disclosure(self):
        root = ROOT.parent / "studio-extended-demo"
        names = [identity + ".json" for identity in SCOPES["extended"]]
        self.assertEqual({p.name for p in root.iterdir()},
                         set(names + ["dashboard.html", "manifest.json", "index.html"]))
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "collection"
            manifest = collect([root / name for name in names], target, "extended")
            self.assertEqual(manifest["totals"],
                             {"tests": 47, "passed": 47, "failed": 0, "skipped": 0})
            for file in target.iterdir():
                self.assertEqual(file.read_bytes(), (root / file.name).read_bytes())
        page = (root / "index.html").read_text(encoding="utf-8")
        parser = Links()
        parser.feed(page)
        self.assertFalse(parser.remote_assets)
        self.assertEqual(len(parser.code_regions), 2)
        for name in names + ["dashboard.html", "manifest.json"]:
            self.assertIn(name, parser.links)
        for label in ("47/47", "46889147216", "Alpha 8", "December 2, 2026"):
            self.assertIn(label, page)
        self.assertIn("studio-extended-demo/", (ROOT.parent / "index.html").read_text())

    def test_report_links_and_readable_command_blocks(self):
        for demo, scope in (("studio-demo", "all"), ("studio-extended-demo", "extended")):
            root = ROOT.parent / demo
            page = (root / "index.html").read_text()
            parser = Links()
            parser.feed(page)
            for i, identity in enumerate(SCOPES[scope], 1):
                self.assertIn(f"dashboard.html#run-{i}", parser.links)
                self.assertIn(identity + ".json", parser.links)
            self.assertEqual(page.count('class="raw-link"'), len(SCOPES[scope]))
            self.assertIn("white-space:pre-wrap;overflow-wrap:anywhere", page)

    def test_forced_color_primary_link(self):
        for demo in ("studio-demo", "studio-extended-demo"):
            page = (ROOT.parent / demo / "index.html").read_text()
            self.assertIn("@media(forced-colors:active)", page)
            self.assertIn("border:2px solid LinkText;color:LinkText;background:Canvas;text-decoration:underline", page)
