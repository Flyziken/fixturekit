import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest

from iot_fixturekit.har_replay import run_har_replay
from iot_fixturekit.json_import import run_json_import

WORKSPACES_DIR = Path(__file__).resolve().parents[3]
TAPO_ROOT = WORKSPACES_DIR / "tapo-s200b-h200-homeassistant"
COSA_ROOT = WORKSPACES_DIR / "cosa-ha"


def _load_module_direct(name, file_path):
    spec = importlib.util.spec_from_file_location(name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _load_cosa_parse_endpoint():
    """Load real cosa_v2.api.parse_endpoint without requiring Home Assistant or live aiohttp."""
    pkg = types.ModuleType("cosa_v2")
    pkg.__path__ = [str(COSA_ROOT / "custom_components" / "cosa_v2")]
    sys.modules.setdefault("cosa_v2", pkg)

    if "aiohttp" not in sys.modules:
        fake_aiohttp = types.ModuleType("aiohttp")
        fake_aiohttp.ClientError = Exception
        fake_aiohttp.ClientSession = object
        sys.modules["aiohttp"] = fake_aiohttp

    _load_module_direct("cosa_v2.models", COSA_ROOT / "custom_components" / "cosa_v2" / "models.py")
    api_mod = _load_module_direct("cosa_v2.api", COSA_ROOT / "custom_components" / "cosa_v2" / "api.py")
    return api_mod.parse_endpoint


class RealIntegrationExamplesTests(unittest.TestCase):
    def test_tapo_existing_json_fixture_non_destructive(self):
        if not TAPO_ROOT.exists():
            self.skipTest("tapo-s200b-h200-homeassistant workspace not present")
        parser_path = TAPO_ROOT / "custom_components" / "tapo_s200b_cloud" / "event_parser.py"
        fixture_dir = TAPO_ROOT / "tests" / "fixtures"
        fixture_file = fixture_dir / "mixed-events.json"
        before_sha = hashlib.sha256(fixture_file.read_bytes()).hexdigest()

        event_parser = _load_module_direct("tapo_event_parser", parser_path)
        button = {"deviceId": "btn-1", "model": "S200B"}

        def process_tapo(payload, _meta):
            return [
                {
                    "log_id": ev["log_id"],
                    "action": ev["action"],
                }
                for ev in (event_parser.normalize_event(item, button) for item in payload["data"])
                if ev is not None
            ]

        manifest = {
            "schema_version": 1,
            "scenario": "tapo-mixed-events-json",
            "steps": [
                {
                    "file": "mixed-events.json",
                    "advance_ms": 0,
                    "expected": [
                        {"log_id": 101, "action": "single_click"},
                        {"log_id": 102, "action": "double_click"},
                        {"log_id": 103, "action": "rotate_clockwise"},
                        {"log_id": 104, "action": "rotate_anti_clockwise"},
                        {"log_id": 105, "action": "unknown"},
                    ],
                }
            ],
        }
        report = run_json_import(manifest, fixture_dir=fixture_dir, processor=process_tapo)
        self.assertEqual(report["status"], "pass")
        self.assertEqual(hashlib.sha256(fixture_file.read_bytes()).hexdigest(), before_sha)
        self.assertEqual(report["integrity"]["files"], [{"path": "mixed-events.json", "sha256": before_sha}])

    def test_cosa_multi_step_outage_and_recovery(self):
        if not COSA_ROOT.exists():
            self.skipTest("cosa-ha workspace not present")
        parse_endpoint = _load_cosa_parse_endpoint()
        cosa_fixture = COSA_ROOT / "tests" / "fixtures" / "cosa-endpoint.json"
        before_sha = hashlib.sha256(cosa_fixture.read_bytes()).hexdigest()

        def process_cosa(payload, _meta):
            snap = parse_endpoint(payload["data"], "endpoint-test-1")
            return {
                "device_id": snap.device_id,
                "room_temperature": snap.room_temperature,
                "target_temperature": snap.target_temperature,
                "mode": snap.mode,
                "combi_state": snap.combi_state,
            }

        expected_snap = {
            "device_id": "endpoint-test-1",
            "room_temperature": 21.2,
            "target_temperature": 22.0,
            "mode": "manual",
            "combi_state": "on",
        }

        # 1) Positive + transition check using real cosa-endpoint.json (read-only)
        pass_manifest = {
            "schema_version": 1,
            "scenario": "cosa-endpoint-poll",
            "steps": [
                {"file": "cosa-endpoint.json", "advance_ms": 0, "expected": expected_snap},
                {
                    "file": "cosa-endpoint.json",
                    "advance_ms": 30000,
                    "expected": expected_snap,
                    "expect_transition": "unchanged",
                },
            ],
        }
        r_pass = run_json_import(
            pass_manifest,
            fixture_dir=cosa_fixture.parent,
            processor=process_cosa,
        )
        self.assertEqual(r_pass["status"], "pass")
        self.assertEqual(hashlib.sha256(cosa_fixture.read_bytes()).hexdigest(), before_sha)

        # 2) Multi-step HAR outage + recovery sequence
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_cosa = json.loads(cosa_fixture.read_text(encoding="utf-8"))
            har = {
                "log": {
                    "version": "1.2",
                    "entries": [
                        {
                            "startedDateTime": "2026-12-01T12:00:00.000Z",
                            "request": {"method": "POST", "url": "https://cosa.example.invalid/api/endpoints/getEndpoint", "headers": [], "cookies": []},
                            "response": {"status": 200, "headers": [], "cookies": [], "content": {"mimeType": "application/json", "text": json.dumps(raw_cosa)}},
                        },
                        {
                            "startedDateTime": "2026-12-01T12:00:30.000Z",
                            "request": {"method": "POST", "url": "https://cosa.example.invalid/api/endpoints/getEndpoint", "headers": [], "cookies": []},
                            "response": {"status": 504, "headers": [], "cookies": [], "content": {"text": ""}},
                        },
                        {
                            "startedDateTime": "2026-12-01T12:01:00.000Z",
                            "request": {"method": "POST", "url": "https://cosa.example.invalid/api/endpoints/getEndpoint", "headers": [], "cookies": []},
                            "response": {"status": 200, "headers": [], "cookies": [], "content": {"mimeType": "application/json", "text": json.dumps(raw_cosa)}},
                        },
                    ],
                }
            }
            (root / "cosa-session.har").write_text(json.dumps(har), encoding="utf-8")
            har_manifest = {
                "schema_version": 1,
                "har_file": "cosa-session.har",
                "scenario": "cosa-outage-recovery",
                "use_har_timing": True,
                "steps": [
                    {"request": {"method": "POST", "path": "/api/endpoints/getEndpoint"}, "expected": expected_snap},
                    {"request": {"method": "POST", "path": "/api/endpoints/getEndpoint"}, "expected": expected_snap},
                    {"request": {"method": "POST", "path": "/api/endpoints/getEndpoint"}, "expected": expected_snap},
                ],
            }
            r_har = run_har_replay(har_manifest, fixture_dir=root, processor=process_cosa)
            self.assertEqual(r_har["status"], "error")
            self.assertEqual(r_har["first_failing_step"], 2)
            self.assertEqual(r_har["steps"][0]["status"], "pass")
            self.assertEqual(r_har["steps"][1]["reason"], "timeout")
            self.assertEqual(r_har["steps"][2]["status"], "not-run")
