import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "docs/downloads/fixturekit-studio-offline-p1.pyz"


class ZipappTests(unittest.TestCase):
    def test_exact_archive_and_standalone_flow(self):
        subprocess.run([sys.executable, str(ROOT / "scripts/export_studio_zipapp.py")],
                       check=True, capture_output=True)
        self.assertEqual(hashlib.sha256(APP.read_bytes()).hexdigest(),
                         APP.with_suffix(".pyz.sha256").read_text().split()[0])
        with zipfile.ZipFile(APP) as archive:
            names = archive.namelist()
            self.assertEqual(len(names), 31)
            self.assertEqual(len(names), len(set(names)))
            self.assertNotIn("examples/studio/run_all.py", names)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "studio app.pyz"
            shutil.copyfile(APP, app)

            def call(*args, expected=0):
                result = subprocess.run([sys.executable, "-I", str(app), *args],
                                        cwd=root, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                return result.stdout

            self.assertIn("single-file offline tools", call("--help"))
            call("demo", "--output-dir", "baseline")
            call("authored-demo", "--output-dir", "current", expected=2)
            self.assertIn('"report_status": "error"', call("verify", "current"))
            self.assertIn("Collection status: **PASS**", call("summary", "baseline"))
            call("compare", "baseline", "current", "--format", "html", "--output", "comparison.html")
            self.assertIn("New execution error", (root / "comparison.html").read_text(encoding="utf-8"))
            for name in ("baseline", "current"):
                call("history", "--history", "history", "add", name, name)
            call("history", "--history", "history", "browse", "--scope", "all", "--output-dir", "browse")
            self.assertTrue((root / "browse/index.html").is_file())
            call("run", "--output-dir", "never", expected=2)
            self.assertFalse((root / "never").exists())
            for name, demo in (("baseline", "studio-demo"), ("current", "studio-attention-demo")):
                for path in (root / name).iterdir():
                    with zipfile.ZipFile(APP) as archive:
                        self.assertEqual(path.read_bytes(), archive.read("docs/" + demo + "/" + path.name))
