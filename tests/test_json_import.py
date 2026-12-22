import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from iot_fixturekit.json_import import main, resolve_safe_relative_path, run_json_import


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class JsonImportTests(unittest.TestCase):
    def test_single_and_multi_json_fixtures_preserve_originals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f1 = root / "poll_1.json"
            f2 = root / "sub" / "poll_2.json"
            f2.parent.mkdir()
            f1.write_text(json.dumps({"status": "ok", "temp": 20}), encoding="utf-8")
            f2.write_text(json.dumps({"status": "ok", "temp": 22}), encoding="utf-8")
            h1, h2 = _sha256(f1), _sha256(f2)

            manifest = {
                "schema_version": 1,
                "scenario": "multi-poll",
                "steps": [
                    {"file": "poll_1.json", "advance_ms": 0, "expected": {"status": "ok", "temp": 20}},
                    {
                        "file": "sub/poll_2.json",
                        "advance_ms": 1500,
                        "expected": {"status": "ok", "temp": 22},
                        "expect_transition": "changed",
                    },
                ],
            }
            report1 = run_json_import(manifest, fixture_dir=root)
            report2 = run_json_import(manifest, fixture_dir=root)

            self.assertEqual(report1, report2)
            self.assertEqual(report1["status"], "pass")
            self.assertEqual(report1["summary"], {"total": 2, "passed": 2, "failed": 0, "errors": 0, "not_run": 0})
            self.assertIsNone(report1["first_failing_step"])
            self.assertEqual([s["elapsed_ms"] for s in report1["steps"]], [0, 1500])
            self.assertEqual(report1["steps"][1]["state_transition"], "pass")
            self.assertEqual(_sha256(f1), h1)
            self.assertEqual(_sha256(f2), h2)
            self.assertEqual(
                report1["integrity"]["files"],
                [{"path": "poll_1.json", "sha256": h1}, {"path": "sub/poll_2.json", "sha256": h2}],
            )

    def test_nested_payload_and_extract_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "nested.json").write_text(
                json.dumps({"meta": {"seq": 1}, "device": {"state": {"power": "on", "watts": 12}}}),
                encoding="utf-8",
            )
            manifest = {
                "schema_version": 1,
                "steps": [
                    {
                        "file": "nested.json",
                        "extract_path": "device.state",
                        "expected": {"power": "on", "watts": 12},
                    }
                ],
            }
            report = run_json_import(manifest, fixture_dir=root)
            self.assertEqual(report["status"], "pass")

    def test_expectation_and_transition_mismatches_without_raw_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.json").write_text(json.dumps({"secret_label": "ok", "val": 10}), encoding="utf-8")
            (root / "b.json").write_text(json.dumps({"secret_label": "ok", "val": 10}), encoding="utf-8")
            manifest = {
                "schema_version": 1,
                "steps": [
                    {"file": "a.json", "expected": {"secret_label": "ok", "val": 99}},
                    {
                        "file": "b.json",
                        "advance_ms": 500,
                        "expected": {"secret_label": "ok", "val": 10},
                        "expect_transition": "changed",
                    },
                ],
            }
            report = run_json_import(manifest, fixture_dir=root)
            self.assertEqual(report["status"], "fail")
            self.assertEqual(report["first_failing_step"], 1)
            self.assertEqual(report["steps"][0]["reason"], "expectation-mismatch")
            self.assertEqual(report["steps"][0]["differences"], {"values_changed": 1})
            self.assertEqual(report["steps"][1]["reason"], "state-transition-mismatch")
            self.assertEqual(report["steps"][1]["state_transition"], "fail")
            self.assertNotIn("secret_label", json.dumps(report))

    def test_missing_and_malformed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok.json").write_text('{"a": 1}', encoding="utf-8")
            (root / "bad.json").write_text('{"a": NaN}', encoding="utf-8")

            missing_manifest = {
                "schema_version": 1,
                "steps": [
                    {"file": "missing.json", "expected": {"a": 1}},
                    {"file": "ok.json", "expected": {"a": 1}},
                ],
            }
            r_missing = run_json_import(missing_manifest, fixture_dir=root)
            self.assertEqual(r_missing["status"], "error")
            self.assertEqual(r_missing["steps"][0]["reason"], "missing-response")
            self.assertEqual(r_missing["steps"][1]["status"], "not-run")

            bad_manifest = {
                "schema_version": 1,
                "steps": [{"file": "bad.json", "expected": {"a": 1}}],
            }
            r_bad = run_json_import(bad_manifest, fixture_dir=root)
            self.assertEqual(r_bad["status"], "error")
            self.assertEqual(r_bad["steps"][0]["reason"], "response-validation-error")
            self.assertNotIn("NaN", json.dumps(r_bad))

    def test_windows_style_relative_path_and_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dir").mkdir()
            (root / "dir" / "item.json").write_text('{"ok": true}', encoding="utf-8")
            resolved, posix_rel = resolve_safe_relative_path(root, r"dir\item.json")
            self.assertEqual(posix_rel, "dir/item.json")
            self.assertTrue(resolved.exists())

            for bad in ("../escape.json", "dir/../../escape.json", "/etc/passwd", r"C:\secret.json", r"\\host\share\a.json", "a\x00b.json"):
                with self.assertRaises(ValueError):
                    resolve_safe_relative_path(root, bad)

    def test_symlink_boundaries_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "fixtures"
            root.mkdir()
            outside = base / "outside.json"
            outside.write_text('{"ok": true}', encoding="utf-8")
            link = root / "link.json"
            try:
                os.symlink(outside, link)
            except OSError:
                self.skipTest("symlinks unavailable in this environment")
            manifest = {"schema_version": 1, "steps": [{"file": "link.json", "expected": {"ok": True}}]}
            report = run_json_import(manifest, fixture_dir=root)
            self.assertEqual(report["status"], "error")
            self.assertEqual(report["steps"][0]["reason"], "response-validation-error")

    def test_file_size_limit_and_sensitive_data_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "big.json").write_text(json.dumps({"data": "x" * 200}), encoding="utf-8")
            big_manifest = {"schema_version": 1, "steps": [{"file": "big.json", "expected": {}}]}
            r_big = run_json_import(big_manifest, fixture_dir=root, max_bytes=64)
            self.assertEqual(r_big["status"], "error")
            self.assertEqual(r_big["steps"][0]["reason"], "response-validation-error")

            (root / "secret.json").write_text(json.dumps({"token": "super-secret-value-12345"}), encoding="utf-8")
            sec_manifest = {"schema_version": 1, "steps": [{"file": "secret.json", "expected": {}}]}
            r_sec = run_json_import(sec_manifest, fixture_dir=root)
            self.assertEqual(r_sec["status"], "error")
            self.assertEqual(r_sec["steps"][0]["reason"], "security-audit-finding")
            self.assertNotIn("super-secret-value-12345", json.dumps(r_sec))

    def test_pinned_sha256_integrity_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.json").write_text('{"v": 1}', encoding="utf-8")
            manifest = {
                "schema_version": 1,
                "steps": [{"file": "a.json", "sha256": "0" * 64, "expected": {"v": 1}}],
            }
            report = run_json_import(manifest, fixture_dir=root)
            self.assertEqual(report["status"], "error")
            self.assertEqual(report["steps"][0]["reason"], "integrity-mismatch")

    def test_original_file_unchanged_on_fail_and_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p_fail = root / "fail.json"
            p_sec = root / "sec.json"
            p_fail.write_text('{"v": 1}', encoding="utf-8")
            p_sec.write_text('{"token": "abc-secret-123"}', encoding="utf-8")
            h_fail, h_sec = _sha256(p_fail), _sha256(p_sec)

            r1 = run_json_import({"schema_version": 1, "steps": [{"file": "fail.json", "expected": {"v": 999}}]}, fixture_dir=root)
            r2 = run_json_import({"schema_version": 1, "steps": [{"file": "sec.json", "expected": {}}]}, fixture_dir=root)
            self.assertEqual(r1["status"], "fail")
            self.assertEqual(r2["status"], "error")
            self.assertEqual(_sha256(p_fail), h_fail)
            self.assertEqual(_sha256(p_sec), h_sec)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.json").write_text('{"v": 1}', encoding="utf-8")
            m_path = root / "manifest.json"
            m_path.write_text(
                json.dumps({"schema_version": 1, "steps": [{"file": "a.json", "expected": {"v": 1}}]}),
                encoding="utf-8",
            )
            self.assertEqual(main(["--manifest", str(m_path)]), 0)
            m_path.write_text(
                json.dumps({"schema_version": 1, "steps": [{"file": "a.json", "expected": {"v": 2}}]}),
                encoding="utf-8",
            )
            self.assertEqual(main(["--manifest", str(m_path)]), 1)
            self.assertEqual(main(["--manifest", str(root / "missing-manifest.json")]), 2)
