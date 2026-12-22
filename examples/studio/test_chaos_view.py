import copy
import unittest

from examples.studio.render_report import render_many, validate_any, report_counts
from examples.studio.chaos_view import CASES, KASA_CASES
from test_render_report import report as climate_report


def report():
    return {"schema_version": 1, "scenario": "network-chaos", "status": "pass",
            "cases": [{"id": identity, "status": "pass"} for identity in CASES]}


class ChaosViewTests(unittest.TestCase):
    def test_pass_and_mixed_view(self):
        self.assertEqual(report_counts(report())["passed"], 3)
        output = render_many([climate_report(), report()])
        self.assertIn("Loopback pilot", output)
        self.assertIn("Run 2 loopback fault checks", output)
        self.assertIn("Synthetic HTTP client on loopback only.", output)

    def test_failure_and_error_are_not_pass(self):
        for status in ("fail", "error"):
            value = report()
            value["cases"][1]["status"] = status
            value["status"] = status
            self.assertEqual(report_counts(value)["failed"], 1)
            self.assertNotIn("All supplied reports passed", render_many([value]))

    def test_reject_invalid_or_inconsistent(self):
        for change in (
            lambda r: r.update(schema_version=True),
            lambda r: r.update(extra="secret"),
            lambda r: r["cases"].pop(),
            lambda r: r["cases"].reverse(),
            lambda r: r["cases"][0].update(status="error"),
            lambda r: r["cases"][0].update(status=[]),
            lambda r: r["cases"][0].update(raw="secret"),
        ):
            value = copy.deepcopy(report())
            change(value)
            with self.assertRaises(ValueError):
                validate_any(value)


    def test_kasa_catalog_is_distinct_and_reports_failure(self):
        value = {"schema_version": 1, "scenario": "kasa-network", "status": "pass",
                 "cases": [{"id": identity, "status": "pass"} for identity in KASA_CASES]}
        self.assertEqual(report_counts(value)["passed"], 5)
        output = render_many([report(), value])
        self.assertIn("Kasa transport resilience", output)
        self.assertIn("Run 2 Kasa transport checks", output)
        value["cases"][-1]["status"] = "error"
        value["status"] = "error"
        self.assertEqual(report_counts(value)["failed"], 1)
        self.assertNotIn("All supplied reports passed", render_many([value]))
        value["scenario"] = "network-chaos"
        with self.assertRaises(ValueError):
            validate_any(value)

    def test_ha_catalog_and_error(self):
        from examples.studio.chaos_view import HA_CASES
        value = {"schema_version": 1, "scenario": "ha-network", "status": "pass",
                 "cases": [{"id": identity, "status": "pass"} for identity in HA_CASES]}
        self.assertEqual(report_counts(value)["passed"], 3)
        output = render_many([report(), value])
        self.assertIn("Home Assistant coordinator resilience", output)
        self.assertIn("Run 2 Home Assistant coordinator checks", output)
        self.assertIn("synthetic Kasa update adapter on loopback.", output)
        value["cases"][-1]["status"] = "error"
        value["status"] = "error"
        self.assertEqual(report_counts(value)["failed"], 1)
        self.assertNotIn("All supplied reports passed", render_many([value]))
        value["scenario"] = "network-chaos"
        with self.assertRaises(ValueError):
            validate_any(value)
