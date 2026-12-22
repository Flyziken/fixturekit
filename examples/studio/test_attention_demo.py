"""Check the authored example independently of the historical passing demos."""
import json
from pathlib import Path
import tempfile
import unittest

from examples.studio.attention_demo import build
from examples.studio.verify_collection import verify

ROOT = Path(__file__).resolve().parents[2] / "docs" / "studio-attention-demo"


class AttentionDemoTests(unittest.TestCase):
    def test_authored_demo_exact_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "collection"
            manifest = build(out)
            self.assertEqual(manifest["status"], "error")
            self.assertEqual(manifest["totals"], {"tests": 30, "passed": 29,
                                                "failed": 1, "skipped": 0})
            for p in out.iterdir():
                self.assertEqual(p.read_bytes(), (ROOT / p.name).read_bytes())
        self.assertEqual(verify(ROOT)["report_status"], "error")

    def test_explicit_disclosure_and_navigation(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("The failure and error below are authored examples.", page)
        self.assertIn("../studio-demo/", page)
        self.assertIn("studio-attention-demo/", (ROOT.parent / "index.html").read_text())
        output = (ROOT / "dashboard.html").read_text(encoding="utf-8")
        panel = output.split('<aside class="attention"', 1)[1].split("</aside>", 1)[0]
        self.assertLess(panel.index('href="#run-1"'), panel.index('href="#run-3"'))
        self.assertIn("Environment: stage execution failed", panel)
        self.assertIn("measurement change: expectation mismatch", panel)
        self.assertNotIn('href="#run-2"', panel)
        self.assertNotIn('href="#run-4"', panel)
