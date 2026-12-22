"""Exercise the portable archive outside the source checkout."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
ZIP = ROOT / "docs/downloads/fixturekit-studio-offline-p1.zip"


class PortableStudioTests(unittest.TestCase):
    def test_current_source_export_is_deterministic(self):
        code = ("import sys;sys.path.insert(0,sys.argv[1]);"
                "from export_studio_portable import export;"
                "[export(p) for p in sys.argv[2:]]")
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "a.zip", Path(tmp) / "b.zip"
            subprocess.run([sys.executable, "-c", code, str(ROOT / "scripts"), str(first), str(second)],
                           check=True, capture_output=True)
            self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_exact_export_and_isolated_workflow(self):
        subprocess.run([sys.executable, str(ROOT / "scripts/export_studio_portable.py")],
                       check=True, capture_output=True)
        expected = ZIP.with_suffix(".zip.sha256").read_text().split()[0]
        self.assertEqual(hashlib.sha256(ZIP.read_bytes()).hexdigest(), expected)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(ZIP) as z:
                names = z.namelist()
                self.assertEqual(len(names), len(set(names)))
                self.assertEqual(len(names), 30)
                self.assertNotIn("examples/studio/run_all.py", names)
                self.assertTrue(all(not n.startswith("/") and ".." not in n.split("/") for n in names))
                z.extractall(root)

            def call(*args, expected=0):
                # -I would remove the extracted package from sys.path; insert only
                # the explicit extraction directory in the isolated interpreter.
                code = "import sys,runpy;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('examples.studio',run_name='__main__')"
                result = subprocess.run([sys.executable, "-I", "-c", code, str(root), *args],
                                        cwd=root, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                return result.stdout

            self.assertIn("portable offline tools", call("--help"))
            call("demo", "--output-dir", "demo")
            self.assertIn('"integrity": "pass"', call("verify", "demo"))
            self.assertIn("Collection status: **PASS**", call("summary", "demo"))
            call("compare", "demo", "docs/studio-attention-demo", "--format", "html",
                 "--output", "comparison.html")
            self.assertIn("New execution error", (root / "comparison.html").read_text(encoding="utf-8"))
            call("history", "--history", "history", "add", "baseline", "demo")
            call("history", "--history", "history", "add", "current", "docs/studio-attention-demo")
            call("history", "--history", "history", "browse", "--scope", "all", "--output-dir", "browse")
            self.assertTrue((root / "browse/index.html").is_file())
            call("run", "--output-dir", "never", expected=2)
            self.assertFalse((root / "never").exists())
