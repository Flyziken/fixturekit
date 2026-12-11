from __future__ import annotations

"""Shared step-level diagnostic contract for CLI, scenario editor, and Studio.

All diagnostic reports use bounded, fixed-vocabulary categories and structural
diff counts so raw payload values, credentials, host paths, and exception
messages are never emitted in default reports.
"""

from collections import Counter

SCHEMA_VERSION = 1
REPORT_TYPE = "step-diagnostics"

STATUS_VALUES = frozenset({"pass", "fail", "error", "not-run"})
STEP_CHECK_VALUES = frozenset({"pass", "fail", "error", "not-run"})
TRANSITION_VALUES = frozenset({"pass", "fail", "not-applicable", "not-run"})

FAILURE_REASONS = frozenset({
    "response-validation-error",
    "expectation-mismatch",
    "state-transition-mismatch",
    "missing-response",
    "timeout",
    "security-audit-finding",
    "integrity-mismatch",
    "reader-error",
    "unexpected-frame-count",
    "comparison-error",
})

SOURCE_KINDS = frozenset({"json-directory", "har", "synthetic-manifest"})


def safe_diff_summary(expected, observed):
    """Return bounded structural diff category counts without raw values or keys."""
    counts = Counter()
    _walk_diff(expected, observed, counts, depth=0)
    return {k: counts[k] for k in sorted(counts) if counts[k] > 0}


def _walk_diff(expected, observed, counts, depth):
    if depth > 64:
        counts["depth_limit_exceeded"] += 1
        return
    if type(expected) is not type(observed):
        # Allow int/float numeric comparison like DeepDiff/compare_synthetic
        if isinstance(expected, (int, float)) and isinstance(observed, (int, float)) and not isinstance(expected, bool) and not isinstance(observed, bool):
            if expected != observed:
                counts["values_changed"] += 1
            return
        counts["type_changes"] += 1
        return
    if isinstance(expected, dict):
        expected_keys = set(expected.keys())
        observed_keys = set(observed.keys())
        added = len(observed_keys - expected_keys)
        removed = len(expected_keys - observed_keys)
        if added:
            counts["dictionary_item_added"] += added
        if removed:
            counts["dictionary_item_removed"] += removed
        for key in expected_keys & observed_keys:
            _walk_diff(expected[key], observed[key], counts, depth + 1)
        return
    if isinstance(expected, list):
        if len(observed) > len(expected):
            counts["iterable_item_added"] += len(observed) - len(expected)
        elif len(expected) > len(observed):
            counts["iterable_item_removed"] += len(expected) - len(observed)
        for exp_item, obs_item in zip(expected, observed):
            _walk_diff(exp_item, obs_item, counts, depth + 1)
        return
    if expected != observed:
        counts["values_changed"] += 1


def evaluate_transition(expect_transition, previous_state, current_state):
    """Evaluate an optional state-transition expectation between consecutive steps.

    Supported ``expect_transition`` values:
    - ``None``: ``"not-applicable"``
    - ``"changed"``: passes if ``previous_state is not None`` and ``current_state != previous_state``
    - ``"unchanged"``: passes if ``previous_state is not None`` and ``current_state == previous_state``
    """
    if expect_transition is None:
        return "not-applicable", {}
    if expect_transition not in ("changed", "unchanged"):
        raise ValueError("unsupported expect_transition")
    if previous_state is None:
        # First step cannot have a prior state transition unless compared against initial baseline;
        # treat missing prior state as failed transition.
        return "fail", {"transition_missing_prior": 1}
    changed = current_state != previous_state
    if expect_transition == "changed":
        return ("pass", {}) if changed else ("fail", {"transition_expected_changed": 1})
    return ("pass", {}) if not changed else ("fail", {"transition_expected_unchanged": 1})


def build_step_record(
    step,
    *,
    elapsed_ms,
    status,
    reason=None,
    response_validation="pass",
    expectation_check="pass",
    state_transition="not-applicable",
    differences=None,
):
    """Build a single validated step diagnostic record."""
    if type(step) is not int or step < 1:
        raise ValueError("invalid step number")
    if status not in STATUS_VALUES:
        raise ValueError("invalid step status")
    if reason is not None and reason not in FAILURE_REASONS:
        raise ValueError("invalid failure reason")
    if response_validation not in STEP_CHECK_VALUES:
        raise ValueError("invalid response_validation")
    if expectation_check not in STEP_CHECK_VALUES:
        raise ValueError("invalid expectation_check")
    if state_transition not in TRANSITION_VALUES:
        raise ValueError("invalid state_transition")
    record = {
        "step": step,
        "elapsed_ms": elapsed_ms,
        "status": status,
        "response_validation": response_validation,
        "expectation_check": expectation_check,
        "state_transition": state_transition,
    }
    if reason is not None:
        record["reason"] = reason
    if differences:
        record["differences"] = {
            str(k): int(v) for k, v in sorted(differences.items())
            if type(v) is int and v >= 0
        }
    return record


def finalize_report(
    *,
    scenario,
    source_kind,
    stage,
    steps,
    status=None,
    integrity=None,
):
    """Build a complete, schema-validated step-diagnostics report."""
    if source_kind not in SOURCE_KINDS:
        raise ValueError("invalid source_kind")
    passed = sum(1 for s in steps if s["status"] == "pass")
    failed = sum(1 for s in steps if s["status"] == "fail")
    errors = sum(1 for s in steps if s["status"] == "error")
    not_run = sum(1 for s in steps if s["status"] == "not-run")
    first_failing = next(
        (s["step"] for s in steps if s["status"] in ("fail", "error")),
        None,
    )
    if status is None:
        if errors > 0:
            status = "error"
        elif failed > 0:
            status = "fail"
        elif not steps:
            status = "error"
        else:
            status = "pass"
    report = {
        "schema_version": SCHEMA_VERSION,
        "report_type": REPORT_TYPE,
        "scenario": str(scenario),
        "source_kind": source_kind,
        "status": status,
        "stage": stage,
        "first_failing_step": first_failing,
        "summary": {
            "total": len(steps),
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "not_run": not_run,
        },
        "steps": steps,
    }
    if integrity is not None:
        report["integrity"] = integrity
    return report
