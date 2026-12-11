import html

from iot_fixturekit.diagnostics import (
    FAILURE_REASONS,
    REPORT_TYPE,
    SOURCE_KINDS,
    STATUS_VALUES,
    STEP_CHECK_VALUES,
    TRANSITION_VALUES,
)

STAGES = frozenset({"manifest", "integrity", "security", "replay", "comparison", "transition", "complete"})
SOURCE_LABELS = {
    "json-directory": "JSON directory import",
    "har": "HAR offline replay",
    "synthetic-manifest": "Synthetic scenario",
}


def is_step_diagnostics(report):
    return type(report) is dict and report.get("report_type") == REPORT_TYPE


def validate(report):
    if not is_step_diagnostics(report):
        raise ValueError("not a step-diagnostics report")
    if type(report.get("schema_version")) is not int or report["schema_version"] != 1:
        raise ValueError("unsupported step-diagnostics version")
    if not isinstance(report.get("scenario"), str) or not report["scenario"]:
        raise ValueError("invalid scenario")
    if report.get("source_kind") not in SOURCE_KINDS:
        raise ValueError("invalid source_kind")
    if report.get("status") not in ("pass", "fail", "error"):
        raise ValueError("invalid status")
    if report.get("stage") not in STAGES:
        raise ValueError("invalid stage")
    steps = report.get("steps")
    if type(steps) is not list:
        raise ValueError("invalid steps")
    for idx, step in enumerate(steps, 1):
        if type(step) is not dict or step.get("step") != idx:
            raise ValueError("invalid step index")
        if step.get("status") not in STATUS_VALUES:
            raise ValueError("invalid step status")
        elapsed = step.get("elapsed_ms")
        if step["status"] == "not-run":
            if elapsed is not None:
                raise ValueError("not-run step must not have elapsed_ms")
        elif type(elapsed) is not int or elapsed < 0:
            raise ValueError("invalid elapsed_ms")
        reason = step.get("reason")
        if reason is not None and reason not in FAILURE_REASONS:
            raise ValueError("invalid failure reason")
        if step.get("response_validation") not in STEP_CHECK_VALUES:
            raise ValueError("invalid response_validation")
        if step.get("expectation_check") not in STEP_CHECK_VALUES:
            raise ValueError("invalid expectation_check")
        if step.get("state_transition") not in TRANSITION_VALUES:
            raise ValueError("invalid state_transition")
        diffs = step.get("differences")
        if diffs is not None:
            if type(diffs) is not dict or not all(
                isinstance(k, str) and type(v) is int and v >= 0 for k, v in diffs.items()
            ):
                raise ValueError("invalid differences summary")
    return report


def title(report):
    return f'{report["scenario"]} ({SOURCE_LABELS[report["source_kind"]]})'


def counts(report):
    summary = report.get("summary")
    if type(summary) is dict and all(
        type(summary.get(k)) is int for k in ("total", "passed", "failed", "errors", "not_run")
    ):
        return {
            "tests": summary["total"],
            "passed": summary["passed"],
            "failed": summary["failed"] + summary["errors"],
            "skipped": summary["not_run"],
        }
    steps = report["steps"]
    return {
        "tests": len(steps),
        "passed": sum(1 for s in steps if s["status"] == "pass"),
        "failed": sum(1 for s in steps if s["status"] in ("fail", "error")),
        "skipped": sum(1 for s in steps if s["status"] == "not-run"),
    }


def _badge(status):
    label = status.upper().replace("-", " ")
    css = "not-run" if status == "not-run" else ("pass" if status == "pass" else ("fail" if status in ("fail", "error") else "not-run"))
    return f'<span class="state {css}">{html.escape(label)}</span>'


def _format_diff(diffs):
    if not diffs:
        return "—"
    return ", ".join(f'{k.replace("_", " ")}: {v}' for k, v in sorted(diffs.items()))


def section(report, index, metric_cards):
    validate(report)
    overall = report["status"]
    first_fail = report.get("first_failing_step")
    jump_link = ""
    if type(first_fail) is int and first_fail >= 1:
        jump_link = (
            f'<p class="jump-link"><a href="#run-{index}-step-{first_fail}">'
            f'Jump to first failing step (Step {first_fail})</a></p>'
        )

    rows = []
    for step in report["steps"]:
        num = step["step"]
        elapsed = "—" if step["elapsed_ms"] is None else f'{step["elapsed_ms"]} ms'
        reason = step.get("reason")
        reason_text = reason.replace("-", " ") if reason else "—"
        diff_text = _format_diff(step.get("differences"))
        trans_text = "N/A" if step["state_transition"] == "not-applicable" else step["state_transition"].upper().replace("-", " ")
        rows.append(
            f'<tr id="run-{index}-step-{num}" tabindex="-1">'
            f'<th scope="row">Step {num}</th>'
            f'<td>{html.escape(elapsed)}</td>'
            f'<td>{_badge(step["status"])}</td>'
            f'<td>{html.escape(reason_text)}</td>'
            f'<td>{_badge(step["response_validation"])}</td>'
            f'<td>{_badge(step["expectation_check"])}</td>'
            f'<td>{html.escape(trans_text)}</td>'
            f'<td>{html.escape(diff_text)}</td>'
            f'</tr>'
        )

    return (
        f'<section id="run-{index}" class="report-section" tabindex="-1" aria-labelledby="run-title-{index}">'
        f'<div class="hero"><h2 id="run-title-{index}">Run {index} · {html.escape(title(report))}</h2>'
        f'<span class="state {overall}">{overall.upper()}</span></div>'
        f'{jump_link}'
        f'<div class="metrics">{metric_cards(counts(report))}</div>'
        f'<div class="table-scroll" tabindex="0" role="region" aria-label="Run {index} step diagnostics">'
        f'<table aria-label="Run {index} step diagnostics">'
        f'<thead><tr>'
        f'<th scope="col">Step</th>'
        f'<th scope="col">Virtual time</th>'
        f'<th scope="col">Status</th>'
        f'<th scope="col">Failure category</th>'
        f'<th scope="col">Response validation</th>'
        f'<th scope="col">Expectation</th>'
        f'<th scope="col">State transition</th>'
        f'<th scope="col">Safe diff summary</th>'
        f'</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody>'
        f'</table></div></section>'
    )
