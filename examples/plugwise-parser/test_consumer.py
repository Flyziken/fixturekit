"""Offline synthetic XML audit and actual Plugwise utility contracts."""
from importlib.metadata import version
import math
from pathlib import Path
import tempfile
import unittest
from xml.etree.ElementTree import ElementTree as Tree, SubElement

from defusedxml import ElementTree
from plugwise.util import check_heater_central, format_measure

from iot_fixturekit import build_fixture, FixtureError
from iot_fixturekit.audit import audit_file, audit_json

SAMPLE = Path(__file__).with_name("domain.xml")
POLICY = {"type": "object", "fields": {
    "energy": {"type": "number", "min": 0, "max": 1000},
    "battery": {"type": "integer", "min": 0, "max": 100},
    "voltage": {"type": "number", "min": 0, "max": 300},
}}


def project_measurements(root):
    expected_units = {"energy": "kWh", "battery": "%", "voltage": "V"}
    values = {}
    for node in root.findall("./measurements/measurement"):
        kind, unit = node.get("type"), node.get("unit")
        if kind not in expected_units or kind in values or unit != expected_units[kind]:
            raise FixtureError("invalid measurement schema")
        if len(node) or node.text is None:
            raise FixtureError("invalid measurement value")
        try:
            if not math.isfinite(float(node.text)):
                raise ValueError("nonfinite")
            values[kind] = format_measure(node.text, unit)
        except (ValueError, TypeError, OverflowError):
            raise FixtureError("invalid measurement value") from None
    fixture = build_fixture(values, POLICY, profile="plugwise-measurements")
    if audit_json(fixture):
        raise ValueError("normalized fixture findings")
    return fixture["data"]


class PlugwiseConsumerTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(version("plugwise"), "1.17.2")
        self.assertEqual(version("iot-fixturekit"), "0.1.0a9")
        self.root = ElementTree.parse(SAMPLE).getroot()

    def test_audited_xml_preserves_selection_and_measurements(self):
        self.assertEqual(audit_file(SAMPLE, "plugwise"), [])
        self.assertEqual(check_heater_central(self.root), "synthetic-heater-b")
        self.assertEqual(project_measurements(self.root),
                         {"energy": 1.25, "battery": 50, "voltage": 230.0})

    def test_heater_selection_survives_response_reordering(self):
        first = self.root.find("appliance")
        self.root.remove(first)
        self.root.append(first)
        self.assertEqual(check_heater_central(self.root), "synthetic-heater-b")

    def test_firmware_percentage_representation_equivalence(self):
        node = self.root.find("./measurements/measurement[@type='battery']")
        before = project_measurements(self.root)
        node.text = "50"
        self.assertEqual(project_measurements(self.root), before)

    def test_privacy_and_parser_are_separate(self):
        self.root.find("./gateway/short_id").text = "abcdefgh-extra"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.xml"
            Tree(self.root).write(path, encoding="utf-8")
            self.assertTrue(audit_file(path, "plugwise"))
        self.assertEqual(check_heater_central(self.root), "synthetic-heater-b")
        self.assertEqual(project_measurements(self.root)["energy"], 1.25)

    def test_duplicate_measurements_are_rejected_in_both_orders(self):
        parent = self.root.find("measurements")
        original = parent.find("measurement[@type='energy']")
        other = SubElement(parent, "measurement", {"type": "energy", "unit": "kWh"})
        other.text = "2500"
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                if reverse:
                    parent.remove(original)
                    parent.append(original)
                with self.assertRaises(FixtureError):
                    project_measurements(self.root)

    def test_incompatible_unit_rejected(self):
        node = self.root.find("./measurements/measurement[@type='energy']")
        node.text = "125"
        node.set("unit", "V")
        with self.assertRaises(FixtureError):
            project_measurements(self.root)

    def test_unknown_measurement_is_not_silently_projected(self):
        other = SubElement(self.root.find("measurements"), "measurement",
                           {"type": "unknown", "unit": "V"})
        other.text = "1"
        with self.assertRaises(FixtureError):
            project_measurements(self.root)

    def test_empty_and_nonnumeric_measurements_are_rejected(self):
        node = self.root.find("./measurements/measurement[@type='battery']")
        for value in (None, "", "not-a-number", "Infinity"):
            with self.subTest(value=value):
                node.text = value
                with self.assertRaises(FixtureError):
                    project_measurements(self.root)

    def test_missing_measurement_is_not_synthesized(self):
        parent = self.root.find("measurements")
        parent.remove(parent.find("measurement[@type='energy']"))
        with self.assertRaises(FixtureError):
            project_measurements(self.root)

    def test_out_of_policy_measurement_not_accepted(self):
        self.root.find("./measurements/measurement[@type='voltage']").text = "301"
        with self.assertRaises(FixtureError):
            project_measurements(self.root)

    def test_nonfinite_measurement_not_accepted(self):
        self.root.find("./measurements/measurement[@type='energy']").text = "NaN"
        with self.assertRaises(FixtureError):
            project_measurements(self.root)


if __name__ == "__main__":
    unittest.main()
