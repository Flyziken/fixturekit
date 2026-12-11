"""Opt-in local diagnostics for reviewed synthetic scenario manifests."""
import argparse
import json
from pathlib import Path

from iot_fixturekit import FixtureError
from iot_fixturekit.cli import read_json
from examples.diff.compare import compare_synthetic
from examples.scenario.offline_regression import (
    REQUEST, SWITCH_REQUEST, OrderedReplay, load_manifest, manifest_device,
    read_state, read_switch,
)

ERRORS = (FixtureError, ValueError, OSError, TypeError, KeyError, RecursionError)


def diagnose(document, reader=None):
    """Return bounded step indices, elapsed time and categories, never raw values."""
    result = {"schema_version": 1, "status": "error", "stage": "manifest", "steps": []}
    try:
        device = manifest_device(document)
        frames, expected = load_manifest(document)
    except ERRORS:
        return result
    identity, default = (REQUEST, read_state) if device == "climate" else (SWITCH_REQUEST, read_switch)
    session = OrderedReplay(frames, identity)
    reader = default if reader is None else reader
    failed = False
    for index, (step, expectation) in enumerate(zip(document["steps"], expected), 1):
        session.advance(step.get("advance_ms", 0))
        row = {"step": index, "elapsed_ms": session.monotonic_ms()}
        remaining = len(session.frames)
        try:
            observed = reader(session)
        except ERRORS:
            result["steps"].append({**row, "status": "error", "reason": "reader-error"})
            result["stage"] = "replay"
            break
        if len(session.frames) != remaining - 1:
            result["steps"].append({**row, "status": "error", "reason": "unexpected-frame-count"})
            result["stage"] = "replay"
            break
        try:
            differences = compare_synthetic(expectation, observed)
        except ERRORS:
            result["steps"].append({**row, "status": "error", "reason": "comparison-error"})
            result["stage"] = "comparison"
            break
        if differences:
            failed = True
            result["steps"].append({**row, "status": "fail", "reason": "expectation-mismatch",
                                    "differences": differences})
        else:
            result["steps"].append({**row, "status": "pass"})
    else:
        result["status"] = "fail" if failed else "pass"
        result["stage"] = "comparison" if failed else "complete"
        return result
    for index in range(len(result["steps"]) + 1, len(expected) + 1):
        result["steps"].append({"step": index, "status": "not-run"})
    return result


def diagnose_unified(document, reader=None, *, scenario="synthetic-scenario"):
    """Return a unified Studio-compatible step-diagnostics report."""
    from iot_fixturekit.diagnostics import build_step_record, finalize_report
    legacy = diagnose(document, reader=reader)
    steps = []
    for item in legacy["steps"]:
        st = item["status"]
        if st == "not-run":
            steps.append(build_step_record(
                item["step"],
                elapsed_ms=None,
                status="not-run",
                response_validation="not-run",
                expectation_check="not-run",
                state_transition="not-run",
            ))
        elif st == "pass":
            steps.append(build_step_record(
                item["step"],
                elapsed_ms=item["elapsed_ms"],
                status="pass",
                response_validation="pass",
                expectation_check="pass",
                state_transition="not-applicable",
            ))
        elif st == "fail":
            steps.append(build_step_record(
                item["step"],
                elapsed_ms=item["elapsed_ms"],
                status="fail",
                reason=item.get("reason", "expectation-mismatch"),
                response_validation="pass",
                expectation_check="fail",
                state_transition="not-applicable",
                differences=item.get("differences"),
            ))
        else:
            steps.append(build_step_record(
                item["step"],
                elapsed_ms=item["elapsed_ms"],
                status="error",
                reason=item.get("reason", "reader-error"),
                response_validation="error" if item.get("reason") != "comparison-error" else "pass",
                expectation_check="error" if item.get("reason") == "comparison-error" else "not-run",
                state_transition="not-run",
            ))
    return finalize_report(
        scenario=scenario,
        source_kind="synthetic-manifest",
        stage=legacy["stage"],
        steps=steps,
        status=legacy["status"],
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = diagnose(read_json(args.manifest))
    except ERRORS:
        report = {"schema_version": 1, "status": "error", "stage": "manifest", "steps": []}
    print(json.dumps(report, sort_keys=True))
    return {"pass": 0, "fail": 1, "error": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
