from __future__ import annotations

"""Non-destructive HAR migration and deterministic offline replay.

Original HAR files are treated as strictly read-only:
- Bounded read + SHA-256 verification via ``json_import.read_json_readonly``.
- Privacy & credential leakage checks via ``audit.audit_json`` and ``audit._har_findings``.
- Explicit, deterministic request/response matching and selection rules
  (``sequential``, ``first``, ``by-index``) for repeated requests.
- Virtual-time alignment via explicit ``advance_ms`` or HAR ``startedDateTime`` deltas.
- Offline-only execution: zero network sockets or HTTP client calls.
"""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

from .audit import _HAR_SENSITIVE_HEADERS, _har_findings, audit_json
from .core import FixtureError
from .diagnostics import (
    build_step_record,
    evaluate_transition,
    finalize_report,
    safe_diff_summary,
)
from .json_import import (
    MAX_ADVANCE_MS,
    MAX_ELAPSED_MS,
    MAX_JSON_BYTES,
    MAX_STEPS,
    parse_json_bytes,
    read_json_readonly,
    resolve_safe_relative_path,
)
from .policy import compile_policy

_ERRORS = (FixtureError, ValueError, OSError, TypeError, KeyError, RecursionError, UnicodeDecodeError)
SELECTION_MODES = ("sequential", "first", "by-index")


def sanitize_har_headers(headers):
    """Return a copy of HAR header dicts with sensitive header values masked."""
    if not isinstance(headers, list):
        return []
    sanitized = []
    for item in headers:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        value = item.get("value")
        if not isinstance(name, str):
            continue
        if name.lower() in _HAR_SENSITIVE_HEADERS:
            sanitized.append({"name": name, "value": "<redacted>"})
        else:
            sanitized.append({"name": name, "value": value})
    return sanitized


def _parse_har_timestamp_ms(value):
    if not isinstance(value, str) or not value:
        return None
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    return int(round(dt.timestamp() * 1000))


def _headers_match(entry_headers, expected_headers):
    if not expected_headers:
        return True
    if not isinstance(entry_headers, list):
        return False
    lookup = {}
    for item in entry_headers:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            lookup[item["name"].lower()] = item.get("value")
    for key, val in expected_headers.items():
        if lookup.get(str(key).lower()) != val:
            return False
    return True


def _entry_matches(entry, request_spec):
    if not isinstance(entry, dict):
        return False
    req = entry.get("request")
    if not isinstance(req, dict):
        return False
    method = req.get("method")
    url = req.get("url")
    if not isinstance(method, str) or not isinstance(url, str):
        return False
    if method.upper() != request_spec["method"].upper():
        return False
    if "url" in request_spec and url != request_spec["url"]:
        return False
    if "path" in request_spec and urlsplit(url).path != request_spec["path"]:
        return False
    if "headers" in request_spec and not _headers_match(req.get("headers"), request_spec["headers"]):
        return False
    return True


def _extract_response_payload(entry):
    resp = entry.get("response")
    if not isinstance(resp, dict):
        raise FixtureError("invalid HAR response")
    status = resp.get("status")
    if type(status) is not int:
        raise FixtureError("invalid HAR response status")
    if status in (0, 408, 504) or "_error" in resp:
        return {"_timeout": True, "status": status}
    content = resp.get("content", {})
    if not isinstance(content, dict):
        raise FixtureError("invalid HAR response content")
    text = content.get("text")
    if text is None:
        return {"status": status, "body": None}
    if not isinstance(text, str):
        raise FixtureError("invalid HAR response text")
    mime = str(content.get("mimeType", "")).lower()
    if "json" in mime or text.lstrip().startswith(("{", "[")):
        return parse_json_bytes(text.encode("utf-8"))
    return {"status": status, "text": text}


def validate_har_manifest(document):
    """Validate a HAR replay manifest."""
    if type(document) is not dict:
        raise FixtureError("invalid har replay manifest")
    allowed_top = {
        "schema_version", "source_kind", "scenario", "har_file",
        "selection", "audit", "use_har_timing", "steps",
    }
    if not set(document).issubset(allowed_top):
        raise FixtureError("unsupported har manifest fields")
    if type(document.get("schema_version")) is not int or document["schema_version"] != 1:
        raise FixtureError("unsupported har manifest schema_version")
    if document.get("source_kind", "har") != "har":
        raise FixtureError("unsupported source_kind")
    scenario = document.get("scenario", "har-replay")
    if not isinstance(scenario, str) or not scenario:
        raise FixtureError("invalid scenario name")
    har_file = document.get("har_file")
    if not isinstance(har_file, str) or not har_file:
        raise FixtureError("har_file is required")
    selection = document.get("selection", "sequential")
    if selection not in SELECTION_MODES:
        raise FixtureError("unsupported selection mode")
    audit_enabled = document.get("audit", True)
    if type(audit_enabled) is not bool:
        raise FixtureError("invalid audit flag")
    use_har_timing = document.get("use_har_timing", False)
    if type(use_har_timing) is not bool:
        raise FixtureError("invalid use_har_timing flag")
    steps = document.get("steps")
    if type(steps) is not list or not 1 <= len(steps) <= MAX_STEPS:
        raise FixtureError("invalid step count")

    allowed_step = {
        "request", "advance_ms", "expected", "expect_transition",
        "entry_index", "fault", "sha256",
    }
    for step in steps:
        if type(step) is not dict or not set(step).issubset(allowed_step):
            raise FixtureError("invalid har step")
        if "expected" not in step:
            raise FixtureError("har step missing expected")
        if "advance_ms" in step:
            adv = step["advance_ms"]
            if type(adv) is not int or not 0 <= adv <= MAX_ADVANCE_MS:
                raise FixtureError("invalid advance_ms")
        fault = step.get("fault")
        if fault is not None and fault not in ("missing", "timeout"):
            raise FixtureError("unsupported har fault")
        req = step.get("request")
        if fault is None:
            if type(req) is not dict or not isinstance(req.get("method"), str) or not req["method"]:
                raise FixtureError("har step requires request.method")
            if "url" not in req and "path" not in req:
                raise FixtureError("har step request requires url or path")
        if selection == "by-index" and fault is None:
            idx = step.get("entry_index")
            if type(idx) is not int or idx < 0:
                raise FixtureError("by-index selection requires non-negative entry_index")
        if "expect_transition" in step and step["expect_transition"] not in ("changed", "unchanged"):
            raise FixtureError("invalid expect_transition")

    return {
        "scenario": scenario,
        "har_file": har_file,
        "selection": selection,
        "audit": audit_enabled,
        "use_har_timing": use_har_timing,
        "steps": steps,
    }


def run_har_replay(
    manifest,
    *,
    fixture_dir=None,
    base_dir=None,
    processor=None,
    policy=None,
    max_bytes=MAX_JSON_BYTES,
):
    """Execute a non-destructive offline HAR replay and return step diagnostics."""
    scenario_name = "har-replay"
    try:
        if isinstance(manifest, (str, Path)):
            manifest_path = Path(manifest)
            if base_dir is None:
                base_dir = manifest_path.parent
            document, _ = read_json_readonly(manifest_path, limit=max_bytes)
        else:
            document = manifest
        validated = validate_har_manifest(document)
        scenario_name = validated["scenario"]
        if policy is not None:
            compile_policy(policy)
        root = Path(fixture_dir) if fixture_dir is not None else (Path(base_dir) if base_dir is not None else Path("."))
        har_path, har_rel = resolve_safe_relative_path(root, validated["har_file"])
    except _ERRORS:
        return finalize_report(
            scenario=scenario_name,
            source_kind="har",
            stage="manifest",
            steps=[],
            status="error",
        )

    if not har_path.exists():
        steps_count = len(validated["steps"])
        step_records = [
            build_step_record(
                1, elapsed_ms=0, status="error", reason="missing-response",
                response_validation="error", expectation_check="not-run", state_transition="not-run",
            )
        ] + [
            build_step_record(
                i, elapsed_ms=None, status="not-run",
                response_validation="not-run", expectation_check="not-run", state_transition="not-run",
            )
            for i in range(2, steps_count + 1)
        ]
        return finalize_report(
            scenario=scenario_name,
            source_kind="har",
            stage="replay",
            steps=step_records,
        )

    try:
        har_data, har_digest = read_json_readonly(har_path, limit=max_bytes)
        entries = har_data.get("log", {}).get("entries")
        if not isinstance(entries, list):
            raise FixtureError("invalid HAR log.entries")
    except _ERRORS:
        steps_count = len(validated["steps"])
        step_records = [
            build_step_record(
                1, elapsed_ms=0, status="error", reason="response-validation-error",
                response_validation="error", expectation_check="not-run", state_transition="not-run",
            )
        ] + [
            build_step_record(
                i, elapsed_ms=None, status="not-run",
                response_validation="not-run", expectation_check="not-run", state_transition="not-run",
            )
            for i in range(2, steps_count + 1)
        ]
        return finalize_report(
            scenario=scenario_name,
            source_kind="har",
            stage="replay",
            steps=step_records,
        )

    integrity = {"verified": True, "files": [{"path": har_rel, "sha256": har_digest}]}

    if validated["audit"]:
        try:
            findings = set(audit_json(har_data, policy=policy)) | set(_har_findings(har_data))
        except _ERRORS:
            findings = {True}
        if findings:
            steps_count = len(validated["steps"])
            step_records = [
                build_step_record(
                    1, elapsed_ms=0, status="error", reason="security-audit-finding",
                    response_validation="error", expectation_check="not-run", state_transition="not-run",
                )
            ] + [
                build_step_record(
                    i, elapsed_ms=None, status="not-run",
                    response_validation="not-run", expectation_check="not-run", state_transition="not-run",
                )
                for i in range(2, steps_count + 1)
            ]
            return finalize_report(
                scenario=scenario_name,
                source_kind="har",
                stage="security",
                steps=step_records,
                integrity=integrity,
            )

    consumed = set()
    elapsed_ms = 0
    prev_har_ts = None
    previous_state = None
    had_failure = False
    stage = "complete"
    step_records = []
    selection = validated["selection"]
    use_har_timing = validated["use_har_timing"]

    for index, step in enumerate(validated["steps"], 1):
        fault = step.get("fault")
        if fault is not None:
            advance = step.get("advance_ms", 0)
            if elapsed_ms + advance > MAX_ELAPSED_MS:
                advance = 0
            elapsed_ms += advance
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="missing-response" if fault == "missing" else "timeout",
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "replay"
            break

        req_spec = step["request"]
        matched_idx = None
        if selection == "by-index":
            candidate = step["entry_index"]
            if 0 <= candidate < len(entries) and _entry_matches(entries[candidate], req_spec):
                matched_idx = candidate
        elif selection == "first":
            for idx, entry in enumerate(entries):
                if _entry_matches(entry, req_spec):
                    matched_idx = idx
                    break
        else:  # sequential
            for idx, entry in enumerate(entries):
                if idx not in consumed and _entry_matches(entry, req_spec):
                    matched_idx = idx
                    consumed.add(idx)
                    break

        if matched_idx is None:
            advance = step.get("advance_ms", 0)
            elapsed_ms = min(MAX_ELAPSED_MS, elapsed_ms + advance)
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="missing-response",
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "replay"
            break

        entry = entries[matched_idx]
        if "advance_ms" in step:
            advance = step["advance_ms"]
        elif use_har_timing:
            ts = _parse_har_timestamp_ms(entry.get("startedDateTime"))
            if ts is not None and prev_har_ts is not None and ts >= prev_har_ts:
                advance = min(MAX_ADVANCE_MS, ts - prev_har_ts)
            else:
                advance = 0
            if ts is not None:
                prev_har_ts = ts
        else:
            advance = 0

        if elapsed_ms + advance > MAX_ELAPSED_MS:
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="response-validation-error",
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "replay"
            break
        elapsed_ms += advance

        try:
            payload = _extract_response_payload(entry)
        except _ERRORS:
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="response-validation-error",
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "replay"
            break

        if isinstance(payload, dict) and payload.get("_timeout"):
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="timeout",
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "replay"
            break

        try:
            if processor is not None:
                observed = processor(payload, {"step": index, "elapsed_ms": elapsed_ms, "entry_index": matched_idx})
            else:
                observed = payload
        except _ERRORS:
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="reader-error",
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "replay"
            break

        try:
            differences = safe_diff_summary(step["expected"], observed)
            transition_status, transition_diff = evaluate_transition(
                step.get("expect_transition"), previous_state, observed
            )
        except _ERRORS:
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="comparison-error",
                response_validation="pass",
                expectation_check="error",
                state_transition="not-run",
            ))
            stage = "comparison"
            break

        previous_state = observed
        exp_status = "fail" if differences else "pass"
        if differences or transition_status == "fail":
            had_failure = True
            reason = "expectation-mismatch" if differences else "state-transition-mismatch"
            combined_diff = dict(differences)
            combined_diff.update(transition_diff)
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="fail",
                reason=reason,
                response_validation="pass",
                expectation_check=exp_status,
                state_transition=transition_status,
                differences=combined_diff,
            ))
        else:
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="pass",
                response_validation="pass",
                expectation_check="pass",
                state_transition=transition_status,
            ))

    if len(step_records) < len(validated["steps"]):
        for remaining_idx in range(len(step_records) + 1, len(validated["steps"]) + 1):
            step_records.append(build_step_record(
                remaining_idx,
                elapsed_ms=None,
                status="not-run",
                response_validation="not-run",
                expectation_check="not-run",
                state_transition="not-run",
            ))
    elif had_failure:
        stage = "comparison"

    return finalize_report(
        scenario=scenario_name,
        source_kind="har",
        stage=stage,
        steps=step_records,
        integrity=integrity,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run non-destructive offline HAR replay diagnostics")
    parser.add_argument("--manifest", required=True, type=Path, help="Path to HAR replay manifest")
    parser.add_argument("--fixture-dir", type=Path, default=None, help="Override directory containing HAR file")
    parser.add_argument("--policy", type=Path, default=None, help="Optional placeholder audit policy")
    args = parser.parse_args(argv)

    policy = None
    if args.policy is not None:
        try:
            policy, _ = read_json_readonly(args.policy)
        except _ERRORS:
            report = finalize_report(
                scenario="har-replay",
                source_kind="har",
                stage="manifest",
                steps=[],
                status="error",
            )
            print(json.dumps(report, sort_keys=True))
            return 2

    report = run_har_replay(args.manifest, fixture_dir=args.fixture_dir, policy=policy)
    print(json.dumps(report, sort_keys=True))
    return {"pass": 0, "fail": 1, "error": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
