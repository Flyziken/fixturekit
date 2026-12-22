from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest

from examples.studio.compare_collections import compare, main
from examples.studio.comparison_view import render

DOCS = Path(__file__).resolve().parents[2] / "docs"


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.assets = [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            self.links.append(a["href"])
        if tag == "script" or "src" in a or "srcset" in a:
            self.assets.append(tag)


class ComparisonViewTests(unittest.TestCase):
    def test_public_demo_exact_bytes_and_disclosure(self):
        result = compare(DOCS / "studio-demo", DOCS / "studio-attention-demo")
        output = render(result, demonstration=True)
        root = DOCS / "studio-attention-demo"
        self.assertEqual(output.encode("utf-8"), (root / "comparison.html").read_bytes())
        self.assertIn('href="comparison.html"', (root / "index.html").read_text())
        self.assertIn("Authored example.", output)
        self.assertIn("New execution error", output)
        self.assertIn("Not comparable", output)
        self.assertIn("Regression", output)
        self.assertIn("0/0 means that no check ran.", output)
        self.assertNotIn(str(DOCS), output)

    def test_links_and_offline_markup(self):
        result = compare(DOCS / "studio-demo", DOCS / "studio-attention-demo")
        output = render(result)
        markup = Markup()
        markup.feed(output)
        self.assertEqual(len(markup.ids), len(set(markup.ids)))
        self.assertTrue(all(link.startswith("#") and link[1:] in markup.ids for link in markup.links))
        self.assertFalse(markup.assets)
        self.assertIn('role="region" aria-label="Report comparison"', output)
        self.assertIn("Content-Security-Policy", output)
        self.assertNotIn("Authored example", output)

    def test_cli_and_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "comparison.html"
            source = str(DOCS / "studio-demo")
            self.assertEqual(main([source, source, "--format", "html", "--output", str(path)]), 0)
            self.assertIn("No recorded case or stage status transitions", path.read_text())
