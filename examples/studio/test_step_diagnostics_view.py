import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

if __package__:
    from .step_diagnostics_view import render, render_many
else:
    from step_diagnostics_view import render, render_many

from iot_fixturekit.diagnostics import build_step_record, finalize_report
from iot_fixturekit.har_replay import run_har_replay
from iot_fixturekit.json_import import run_json_import


class StudioStepDiagnosticsTests(unittest.TestCase):
    def test_render_json_import_step_diagnostics_with_jump_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "s1.json").write_text(json.dumps({"secret_key": "ok", "temp": 20}), encoding="utf-8")
            (root / "s2.json").write_text(json.dumps({"secret_key": "ok", "temp": 20}), encoding="utf-8")
            report = run_json_import(
                {
                    "schema_version": 1,
                    "scenario": "pilot-json-check",
                    "steps": [
                        {"file": "s1.json", "advance_ms": 0, "expected": {"secret_key": "ok", "temp": 20}},
                        {
                            "file": "s2.json",
                            "advance_ms": 1200,
                            "expected": {"secret_key": "ok", "temp": 25},
                            "expect_transition": "changed",
                        },
                    ],
                },
                fixture_dir=root,
            )
            html_doc = render(report)
            self.assertIn("Step 1", html_doc)
            self.assertIn("Step 2", html_doc)
            self.assertIn("1200 ms", html_doc)
            self.assertIn("expectation mismatch", html_doc)
            self.assertIn("values changed: 1", html_doc)
            self.assertIn('#run-1-step-2', html_doc)
            self.assertIn("Jump to first failing step (Step 2)", html_doc)
            self.assertNotIn("secret_key", html_doc)

    def test_render_har_replay_and_legacy_collection_backwards_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "c.har").write_text(
                json.dumps({
                    "log": {
                        "version": "1.2",
                        "entries": [
                            {
                                "startedDateTime": "2026-12-01T10:00:00.000Z",
                                "request": {"method": "GET", "url": "http://device.local/state", "headers": [], "cookies": []},
                                "response": {"status": 408, "headers": [], "cookies": [], "content": {"text": ""}},
                            }
                        ],
                    }
                }),
                encoding="utf-8",
            )
            har_report = run_har_replay(
                {
                    "schema_version": 1,
                    "scenario": "har-timeout-check",
                    "har_file": "c.har",
                    "steps": [
                        {"request": {"method": "GET", "path": "/state"}, "expected": {}},
                        {"request": {"method": "GET", "path": "/state"}, "expected": {}},
                    ],
                },
                fixture_dir=root,
            )
            self.assertEqual(har_report["status"], "error")
            self.assertEqual(har_report["first_failing_step"], 1)

            legacy_report = {
                "schema_version": 1,
                "scenario": "climate-recovery",
                "status": "pass",
                "stages": [
                    {"name": "environment", "status": "pass"},
                    {"name": "contract", "status": "pass", "tests": 5, "passed": 5, "failed": 0, "skipped": 0},
                    {"name": "upstream", "status": "pass"},
                    {"name": "integration", "status": "pass", "tests": 1, "passed": 1, "failed": 0, "skipped": 0},
                ],
            }
            html_doc = render_many([legacy_report, har_report])
            self.assertIn("Climate recovery", html_doc)
            self.assertIn("har-timeout-check", html_doc)
            self.assertIn('#run-2-step-1', html_doc)
            self.assertIn("NOT RUN", html_doc)
            self.assertIn("timeout", html_doc)

    def test_synthetic_step_diagnostics_report_renders(self):
        report = finalize_report(
            scenario="editor-climate",
            source_kind="synthetic-manifest",
            stage="complete",
            steps=[
                build_step_record(1, elapsed_ms=0, status="pass"),
                build_step_record(2, elapsed_ms=1000, status="pass"),
            ],
        )
        html_doc = render(report)
        self.assertIn("1000 ms", html_doc)

    def test_html_injection_escaped_in_scenario_name(self):
        report = finalize_report(
            scenario="<script>alert(1)</script>",
            source_kind="json-directory",
            stage="complete",
            steps=[build_step_record(1, elapsed_ms=0, status="pass")],
        )
        html_doc = render(report)
        self.assertNotIn("<script>alert(1)</script>", html_doc)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_doc)
