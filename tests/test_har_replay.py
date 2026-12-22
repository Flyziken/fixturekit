import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from iot_fixturekit.har_replay import main, run_har_replay, sanitize_har_headers


def _make_har(entries):
    return {"log": {"version": "1.2", "entries": entries}}


def _entry(method, url, status, body_obj, *, started="2026-12-01T10:00:00.000Z", headers=None, cookies=None):
    return {
        "startedDateTime": started,
        "request": {
            "method": method,
            "url": url,
            "headers": headers or [],
            "cookies": cookies or [],
        },
        "response": {
            "status": status,
            "headers": [],
            "cookies": [],
            "content": {
                "mimeType": "application/json",
                "text": json.dumps(body_obj),
            },
        },
    }


class HarReplayTests(unittest.TestCase):
    def test_sequential_repeated_requests_and_har_timing_preserve_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            har_path = root / "capture.har"
            har = _make_har([
                _entry("GET", "http://device.local/api/state", 200, {"temp": 20}, started="2026-12-01T10:00:00.000Z"),
                _entry("GET", "http://device.local/api/state", 200, {"temp": 22}, started="2026-12-01T10:00:02.500Z"),
            ])
            har_path.write_text(json.dumps(har), encoding="utf-8")
            before_sha = hashlib.sha256(har_path.read_bytes()).hexdigest()

            manifest = {
                "schema_version": 1,
                "source_kind": "har",
                "scenario": "har-repeated-poll",
                "har_file": "capture.har",
                "selection": "sequential",
                "use_har_timing": True,
                "steps": [
                    {"request": {"method": "GET", "path": "/api/state"}, "expected": {"temp": 20}},
                    {
                        "request": {"method": "GET", "path": "/api/state"},
                        "expected": {"temp": 22},
                        "expect_transition": "changed",
                    },
                ],
            }
            r1 = run_har_replay(manifest, fixture_dir=root)
            r2 = run_har_replay(manifest, fixture_dir=root)

            self.assertEqual(r1, r2)
            self.assertEqual(r1["status"], "pass")
            self.assertEqual([s["elapsed_ms"] for s in r1["steps"]], [0, 2500])
            self.assertEqual(r1["steps"][1]["state_transition"], "pass")
            self.assertEqual(hashlib.sha256(har_path.read_bytes()).hexdigest(), before_sha)
            self.assertEqual(r1["integrity"]["files"], [{"path": "capture.har", "sha256": before_sha}])

    def test_selection_modes_first_and_by_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            har = _make_har([
                _entry("GET", "http://device.local/api/state", 200, {"seq": 1}),
                _entry("GET", "http://device.local/api/state", 200, {"seq": 2}),
            ])
            (root / "capture.har").write_text(json.dumps(har), encoding="utf-8")

            m_first = {
                "schema_version": 1,
                "har_file": "capture.har",
                "selection": "first",
                "steps": [
                    {"request": {"method": "GET", "path": "/api/state"}, "expected": {"seq": 1}},
                    {"request": {"method": "GET", "path": "/api/state"}, "expected": {"seq": 1}},
                ],
            }
            self.assertEqual(run_har_replay(m_first, fixture_dir=root)["status"], "pass")

            m_idx = {
                "schema_version": 1,
                "har_file": "capture.har",
                "selection": "by-index",
                "steps": [
                    {"request": {"method": "GET", "path": "/api/state"}, "entry_index": 1, "expected": {"seq": 2}},
                ],
            }
            self.assertEqual(run_har_replay(m_idx, fixture_dir=root)["status"], "pass")

    def test_missing_response_and_timeout_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            har = _make_har([
                _entry("GET", "http://device.local/api/state", 200, {"ok": True}),
                _entry("GET", "http://device.local/api/slow", 408, {}),
            ])
            (root / "capture.har").write_text(json.dumps(har), encoding="utf-8")

            m_missing = {
                "schema_version": 1,
                "har_file": "capture.har",
                "steps": [
                    {"request": {"method": "GET", "path": "/api/state"}, "expected": {"ok": True}},
                    {"request": {"method": "GET", "path": "/api/state"}, "expected": {"ok": True}},
                ],
            }
            r_missing = run_har_replay(m_missing, fixture_dir=root)
            self.assertEqual(r_missing["status"], "error")
            self.assertEqual(r_missing["steps"][0]["status"], "pass")
            self.assertEqual(r_missing["steps"][1]["reason"], "missing-response")

            m_timeout = {
                "schema_version": 1,
                "har_file": "capture.har",
                "steps": [
                    {"request": {"method": "GET", "path": "/api/slow"}, "expected": {}},
                    {"request": {"method": "GET", "path": "/api/state"}, "expected": {"ok": True}},
                ],
            }
            r_timeout = run_har_replay(m_timeout, fixture_dir=root)
            self.assertEqual(r_timeout["status"], "error")
            self.assertEqual(r_timeout["steps"][0]["reason"], "timeout")
            self.assertEqual(r_timeout["steps"][1]["status"], "not-run")

    def test_header_and_cookie_security_audit_blocks_leakage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            har = _make_har([
                _entry(
                    "GET",
                    "http://device.local/api/state",
                    200,
                    {"ok": True},
                    headers=[{"name": "Authorization", "value": "Bearer super-secret-jwt-token"}],
                    cookies=[{"name": "sessionid", "value": "secret-cookie-xyz"}],
                ),
            ])
            (root / "leaky.har").write_text(json.dumps(har), encoding="utf-8")
            manifest = {
                "schema_version": 1,
                "har_file": "leaky.har",
                "steps": [{"request": {"method": "GET", "path": "/api/state"}, "expected": {"ok": True}}],
            }
            report = run_har_replay(manifest, fixture_dir=root)
            self.assertEqual(report["status"], "error")
            self.assertEqual(report["stage"], "security")
            self.assertEqual(report["steps"][0]["reason"], "security-audit-finding")
            dumped = json.dumps(report)
            self.assertNotIn("super-secret-jwt-token", dumped)
            self.assertNotIn("secret-cookie-xyz", dumped)

            masked = sanitize_har_headers([
                {"name": "Authorization", "value": "Bearer secret"},
                {"name": "Accept", "value": "application/json"},
            ])
            self.assertEqual(masked, [
                {"name": "Authorization", "value": "<redacted>"},
                {"name": "Accept", "value": "application/json"},
            ])
            self.assertEqual(
                hashlib.sha256((root / "leaky.har").read_bytes()).hexdigest(),
                hashlib.sha256(json.dumps(har).encode("utf-8")).hexdigest(),
            )

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "c.har").write_text(json.dumps(_make_har([
                _entry("GET", "http://device.local/state", 200, {"v": 1}),
            ])), encoding="utf-8")
            m = root / "har-manifest.json"
            m.write_text(json.dumps({
                "schema_version": 1,
                "har_file": "c.har",
                "steps": [{"request": {"method": "GET", "path": "/state"}, "expected": {"v": 1}}],
            }), encoding="utf-8")
            self.assertEqual(main(["--manifest", str(m)]), 0)
            m.write_text(json.dumps({
                "schema_version": 1,
                "har_file": "c.har",
                "steps": [{"request": {"method": "GET", "path": "/state"}, "expected": {"v": 2}}],
            }), encoding="utf-8")
            self.assertEqual(main(["--manifest", str(m)]), 1)
