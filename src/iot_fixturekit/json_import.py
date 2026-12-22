from __future__ import annotations

"""Non-destructive JSON fixture directory import and deterministic replay.

Original JSON fixture files are treated as strictly read-only:
- Bounded reads via ``_files.read_bounded_file`` (no symlinks, regular files only).
- Relative-path confinement within ``fixture_root`` (blocks traversal & absolute paths).
- SHA-256 digest calculation and optional pinned-digest verification.
- Strict JSON parsing (rejects NaN/Infinity and duplicate keys).
- Optional privacy auditing (``audit_json``) before comparison.
- Step-level diagnostic reporting via ``diagnostics.py`` without raw secret leakage.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys

from ._files import read_bounded_file
from .audit import audit_json
from .core import FixtureError
from .diagnostics import (
    build_step_record,
    evaluate_transition,
    finalize_report,
    safe_diff_summary,
)
from .policy import compile_policy

MAX_JSON_BYTES = 8 * 1024 * 1024
MAX_STEPS = 64
MAX_ADVANCE_MS = 120_000
MAX_ELAPSED_MS = 600_000

_ERRORS = (FixtureError, ValueError, OSError, TypeError, KeyError, RecursionError, UnicodeDecodeError)
_DRIVE_RE = re.compile(r"^[A-Za-z]:")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _reject_constant(_):
    raise FixtureError("non-finite JSON value")


def _finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise FixtureError("non-finite JSON value")
    return result


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FixtureError("duplicate JSON key")
        result[key] = value
    return result


def parse_json_bytes(raw):
    """Strictly decode UTF-8 JSON bytes, rejecting NaN/Infinity and duplicate keys."""
    text = raw.decode("utf-8")
    return json.loads(
        text,
        parse_constant=_reject_constant,
        parse_float=_finite_float,
        object_pairs_hook=_unique_object,
    )


def resolve_safe_relative_path(root, rel_path):
    """Resolve ``rel_path`` strictly inside ``root`` without symlinks or traversal.

    Supports both POSIX (``/``) and Windows (``\\``) separators in ``rel_path``
    so manifests are portable across Windows, macOS, and Linux.
    """
    if not isinstance(rel_path, str) or not rel_path or "\x00" in rel_path:
        raise FixtureError("invalid relative fixture path")
    if rel_path.startswith(("/", "\\")) or _DRIVE_RE.match(rel_path):
        raise FixtureError("absolute fixture path rejected")
    normalized = rel_path.replace("\\", "/")
    parts = [p for p in normalized.split("/") if p]
    if not parts or any(p in (".", "..") for p in parts):
        raise FixtureError("path traversal rejected")
    posix_rel = PurePosixPath(*parts).as_posix()

    root_path = Path(root)
    if not root_path.exists() or not root_path.is_dir() or root_path.is_symlink():
        raise FixtureError("invalid fixture root directory")
    resolved_root = root_path.resolve(strict=True)

    current = root_path
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise FixtureError("symlink component rejected")

    resolved_target = current.resolve(strict=False)
    try:
        resolved_target.relative_to(resolved_root)
    except ValueError as exc:
        raise FixtureError("fixture path escapes root") from exc
    return current, posix_rel


def read_json_readonly(path, *, limit=MAX_JSON_BYTES):
    """Read and strictly parse a regular JSON file without modifying it, returning (data, sha256)."""
    if type(limit) is not int or not 1 <= limit <= MAX_JSON_BYTES:
        raise FixtureError("invalid file size limit")
    raw = read_bounded_file(path, limit)
    digest = hashlib.sha256(raw).hexdigest()
    data = parse_json_bytes(raw)
    return data, digest


def _extract_path(payload, extract_path):
    if extract_path is None:
        return payload
    if not isinstance(extract_path, str) or not extract_path:
        raise FixtureError("invalid extract_path")
    current = payload
    for segment in extract_path.split("."):
        if isinstance(current, dict) and segment in current:
            current = current[segment]
        else:
            raise FixtureError("extract_path not found")
    return current


def validate_manifest(document):
    """Validate a non-destructive JSON import manifest."""
    if type(document) is not dict:
        raise FixtureError("invalid json import manifest")
    allowed_top = {"schema_version", "source_kind", "scenario", "fixture_root", "audit", "steps"}
    if not set(document).issubset(allowed_top):
        raise FixtureError("unsupported manifest fields")
    if type(document.get("schema_version")) is not int or document["schema_version"] != 1:
        raise FixtureError("unsupported manifest schema_version")
    source_kind = document.get("source_kind", "json-directory")
    if source_kind != "json-directory":
        raise FixtureError("unsupported source_kind")
    scenario = document.get("scenario", "json-import")
    if not isinstance(scenario, str) or not scenario:
        raise FixtureError("invalid scenario name")
    fixture_root = document.get("fixture_root", ".")
    if not isinstance(fixture_root, str) or not fixture_root or "\x00" in fixture_root:
        raise FixtureError("invalid fixture_root")
    audit_enabled = document.get("audit", True)
    if type(audit_enabled) is not bool:
        raise FixtureError("invalid audit flag")
    steps = document.get("steps")
    if type(steps) is not list or not 1 <= len(steps) <= MAX_STEPS:
        raise FixtureError("invalid step count")

    allowed_step = {
        "file", "advance_ms", "expected", "expect_transition",
        "extract_path", "sha256", "fault",
    }
    elapsed = 0
    for step in steps:
        if type(step) is not dict or not set(step).issubset(allowed_step):
            raise FixtureError("invalid step structure")
        if "expected" not in step:
            raise FixtureError("step missing expected")
        advance = step.get("advance_ms", 0)
        if type(advance) is not int or not 0 <= advance <= MAX_ADVANCE_MS:
            raise FixtureError("invalid advance_ms")
        elapsed += advance
        if elapsed > MAX_ELAPSED_MS:
            raise FixtureError("virtual clock exceeds limit")
        fault = step.get("fault")
        if fault is not None and fault not in ("missing", "timeout", "unavailable"):
            raise FixtureError("unsupported step fault")
        if fault is None and "file" not in step:
            raise FixtureError("step requires file or fault")
        if "sha256" in step:
            pinned = step["sha256"]
            if not isinstance(pinned, str) or not _SHA256_RE.fullmatch(pinned.lower()):
                raise FixtureError("invalid pinned sha256")
        if "expect_transition" in step and step["expect_transition"] not in ("changed", "unchanged"):
            raise FixtureError("invalid expect_transition")
    return {
        "scenario": scenario,
        "fixture_root": fixture_root,
        "audit": audit_enabled,
        "steps": steps,
    }


def _resolve_fixture_root(manifest_root_spec, base_dir, override_dir):
    if override_dir is not None:
        return Path(override_dir)
    if base_dir is None:
        return Path(manifest_root_spec)
    if manifest_root_spec == ".":
        return Path(base_dir)
    root_path, _ = resolve_safe_relative_path(base_dir, manifest_root_spec)
    return root_path


def run_json_import(
    manifest,
    *,
    fixture_dir=None,
    base_dir=None,
    processor=None,
    policy=None,
    max_bytes=MAX_JSON_BYTES,
):
    """Execute a non-destructive JSON fixture manifest and return step diagnostics."""
    scenario_name = "json-import"
    try:
        if isinstance(manifest, (str, Path)):
            manifest_path = Path(manifest)
            if base_dir is None:
                base_dir = manifest_path.parent
            document, _ = read_json_readonly(manifest_path, limit=max_bytes)
        else:
            document = manifest
        validated = validate_manifest(document)
        scenario_name = validated["scenario"]
        if policy is not None:
            compile_policy(policy)
        root = _resolve_fixture_root(validated["fixture_root"], base_dir, fixture_dir)
        if not root.exists() or not root.is_dir() or root.is_symlink():
            raise FixtureError("invalid fixture root directory")
    except _ERRORS:
        return finalize_report(
            scenario=scenario_name,
            source_kind="json-directory",
            stage="manifest",
            steps=[],
            status="error",
        )

    steps_spec = validated["steps"]
    audit_enabled = validated["audit"]
    step_records = []
    integrity_map = {}
    elapsed_ms = 0
    previous_state = None
    had_failure = False
    stage = "complete"

    for index, step in enumerate(steps_spec, 1):
        elapsed_ms += step.get("advance_ms", 0)
        fault = step.get("fault")
        if fault is not None:
            reason = "missing-response" if fault == "missing" else "timeout"
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason=reason,
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "replay"
            break

        try:
            target_path, rel_posix = resolve_safe_relative_path(root, step["file"])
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

        if not target_path.exists():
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

        try:
            payload, digest = read_json_readonly(target_path, limit=max_bytes)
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

        if rel_posix in integrity_map and integrity_map[rel_posix] != digest:
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="integrity-mismatch",
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "integrity"
            break
        if "sha256" in step and step["sha256"].lower() != digest:
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="integrity-mismatch",
                response_validation="error",
                expectation_check="not-run",
                state_transition="not-run",
            ))
            stage = "integrity"
            break
        integrity_map[rel_posix] = digest

        if audit_enabled:
            try:
                findings = audit_json(payload, policy=policy)
            except _ERRORS:
                findings = [True]
            if findings:
                step_records.append(build_step_record(
                    index,
                    elapsed_ms=elapsed_ms,
                    status="error",
                    reason="security-audit-finding",
                    response_validation="error",
                    expectation_check="not-run",
                    state_transition="not-run",
                ))
                stage = "security"
                break

        try:
            if processor is not None:
                observed = processor(payload, {"step": index, "elapsed_ms": elapsed_ms, "file": rel_posix})
            else:
                observed = _extract_path(payload, step.get("extract_path"))
        except _ERRORS:
            step_records.append(build_step_record(
                index,
                elapsed_ms=elapsed_ms,
                status="error",
                reason="reader-error" if processor is not None else "response-validation-error",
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

    if len(step_records) < len(steps_spec):
        for remaining_idx in range(len(step_records) + 1, len(steps_spec) + 1):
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

    integrity = {
        "verified": True,
        "files": [{"path": path, "sha256": integrity_map[path]} for path in sorted(integrity_map)],
    }
    return finalize_report(
        scenario=scenario_name,
        source_kind="json-directory",
        stage=stage,
        steps=step_records,
        integrity=integrity,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run non-destructive JSON fixture import diagnostics")
    parser.add_argument("--manifest", required=True, type=Path, help="Path to JSON import manifest")
    parser.add_argument("--fixture-dir", type=Path, default=None, help="Override fixture root directory")
    parser.add_argument("--policy", type=Path, default=None, help="Optional placeholder audit policy")
    args = parser.parse_args(argv)

    policy = None
    if args.policy is not None:
        try:
            policy, _ = read_json_readonly(args.policy)
        except _ERRORS:
            report = finalize_report(
                scenario="json-import",
                source_kind="json-directory",
                stage="manifest",
                steps=[],
                status="error",
            )
            print(json.dumps(report, sort_keys=True))
            return 2

    report = run_json_import(args.manifest, fixture_dir=args.fixture_dir, policy=policy)
    print(json.dumps(report, sort_keys=True))
    return {"pass": 0, "fail": 1, "error": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
