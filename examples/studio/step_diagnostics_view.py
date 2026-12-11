import argparse
import html
import json
from pathlib import Path
import sys

if __package__:
    from . import render_report
else:
    import render_report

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


def _validate_any(report):
    if is_step_diagnostics(report):
        return validate(report)
    return render_report.validate_any(report)


def _title_any(report):
    if is_step_diagnostics(report):
        return title(report)
    return render_report.report_title(report)


def _counts_any(report):
    if is_step_diagnostics(report):
        return counts(report)
    return render_report.report_counts(report)


def _attention_details(report):
    if is_step_diagnostics(report):
        first = report.get("first_failing_step")
        failing_steps = [s for s in report["steps"] if s["status"] in ("fail", "error")]
        if not failing_steps:
            return [f'Stage {report["stage"]}: {report["status"].upper()}']
        items = []
        for s in failing_steps[:3]:
            reason = s.get("reason", s["status"]).replace("-", " ")
            items.append(f'Step {s["step"]}: {reason}')
        if first is not None:
            items[0] = f'{items[0]} (first failing step)'
        return items
    return render_report.attention_details(report)


def _next_steps(report):
    if is_step_diagnostics(report):
        return "Jump to the first failing step to inspect response validation, expectation mismatch, and state transition status without exposing raw payload secrets."
    return render_report.next_steps(report)


def _attention_panel(reports):
    failing = [(i, r) for i, r in enumerate(reports, 1) if r["status"] != "pass"]
    if not failing:
        return ""
    failing.sort(key=lambda item: item[1]["status"] != "error")
    items = []
    for index, report in failing:
        details = "".join(f"<li>{html.escape(d)}</li>" for d in _attention_details(report))
        jump = ""
        if is_step_diagnostics(report) and type(report.get("first_failing_step")) is int:
            step_num = report["first_failing_step"]
            jump = f' · <a href="#run-{index}-step-{step_num}">Jump to Step {step_num}</a>'
        items.append(
            f'<li><a href="#run-{index}">Run {index} · {html.escape(_title_any(report))}</a>{jump} '
            f'<span class="state {report["status"]}">{report["status"].upper()}</span>'
            f'<ul>{details}</ul><p><strong>Suggested next step:</strong> '
            f'{html.escape(_next_steps(report))}</p></li>'
        )
    return (
        '<aside class="attention" aria-labelledby="attention-title">'
        '<h2 id="attention-title">Needs attention</h2>'
        '<p>Review execution errors first, then failed expectations. '
        'Expected rejections that matched their contract are not listed.</p>'
        '<ul>' + "".join(items) + '</ul></aside>'
    )


def render_many(reports):
    """Render step-diagnostics and/or legacy Studio reports without modifying P1/P2 render_report.py."""
    if type(reports) is not list or not 1 <= len(reports) <= render_report.MAX_REPORTS:
        raise ValueError("invalid report collection size")
    if all(not is_step_diagnostics(r) for r in reports):
        return render_report.render_many(reports)
    for report in reports:
        _validate_any(report)

    total_counts = {
        key: sum(_counts_any(report)[key] for report in reports)
        for key in ("tests", "passed", "failed", "skipped")
    }
    statuses = [report["status"] for report in reports]
    overall = "error" if "error" in statuses else "fail" if "fail" in statuses else "pass"
    sections = []
    for index, report in enumerate(reports, 1):
        if is_step_diagnostics(report):
            sections.append(section(report, index, render_report.metric_cards))
        else:
            sections.append(render_report.report_section(report, index))
    body_sections = "".join(sections)
    if len(reports) > 1:
        body_sections = body_sections.replace("</section>", '<a class="back-top" href="#top">Back to overview</a></section>')

    metrics = render_report.metric_cards(total_counts)
    if len(reports) == 1:
        page_title = _title_any(reports[0])
        intro = "Report schema v1 · synthetic scenario · no live devices"
        navigation = _attention_panel(reports)
        body_sections = body_sections.replace(f'<div class="metrics">{metrics}</div>', "", 1)
    else:
        page_title = "Scenario step diagnostics"
        intro = f'{len(reports)} supplied reports · {statuses.count("pass")} passed · {statuses.count("fail")} failed · {statuses.count("error")} errors'
        cards = []
        for index, report in enumerate(reports, 1):
            stats = _counts_any(report)
            status = report["status"]
            label = "Step diagnostics" if is_step_diagnostics(report) else "Studio report"
            cards.append(
                f'<li class="run-card"><span class="run-meta">{label}</span>'
                f'<a href="#run-{index}">Run {index} · {html.escape(_title_any(report))}</a>'
                f'<div class="run-bottom"><span>{stats["passed"]}/{stats["tests"]} checks passed</span>'
                f'<span class="state {status}">{status.upper()}</span></div></li>'
            )
        navigation = _attention_panel(reports) + '<nav aria-label="Report navigation"><h2>Runs</h2><ol class="run-grid">' + "".join(cards) + '</ol></nav>'

    verdict = (
        "All supplied reports passed their checks." if overall == "pass"
        else "At least one supplied report failed. Review the details." if overall == "fail"
        else "At least one supplied report has an execution error."
    )
    overview = f'<div class="overview-note"><strong>{verdict}</strong><p>Checks count recorded steps; execution errors leave subsequent steps unexecuted.</p></div>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>FixtureKit Studio · Step diagnostics</title>
<style>
:root{{color-scheme:dark;--bg:#101419;--panel:#191f27;--line:#313b48;--text:#eef2f7;--muted:#aebaca;--accent:#92d9ff;--ok:#8be3ba;--bad:#ffc0b4}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,sans-serif}}
main{{max-width:1120px;margin:auto;padding:40px 28px}}header{{border-bottom:1px solid var(--line);padding-bottom:22px}}
.eyebrow{{color:var(--accent);font-size:12px;font-weight:700;letter-spacing:1.6px;text-transform:uppercase}}h1{{font-size:clamp(28px,4vw,42px);margin:8px 0;line-height:1.2;letter-spacing:-1px}}h2{{font-size:20px;margin:0 0 12px}}
p{{color:var(--muted);margin:8px 0}}.hero{{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}}
.metrics{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:20px 0}}
.metric{{border:1px solid var(--line);background:var(--panel);padding:16px;border-radius:10px;display:grid;gap:4px;min-width:0}}
.metric strong{{font-size:30px;line-height:1.2;font-variant-numeric:tabular-nums}}.metric span{{color:var(--muted);overflow-wrap:anywhere}}
.overview-note{{margin:18px 0 24px}}.overview-note p,.muted{{font-size:13px}}
.run-grid{{list-style:none;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:0;padding:0}}
.run-card{{border:1px solid var(--line);border-radius:10px;padding:15px;background:var(--panel);display:grid;gap:8px;min-width:0}}
.run-meta{{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.5px}}.run-card a{{font-weight:650;overflow-wrap:anywhere;display:block;min-height:24px;padding-block:2px}}
.run-bottom{{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:13px;color:var(--muted)}}
.attention{{border:1px solid var(--line);border-left:4px solid var(--bad);padding:16px;margin:20px 0;border-radius:8px}}.attention ul{{margin-bottom:0}}
table{{width:100%;border-collapse:collapse;text-align:left;background:var(--panel)}}th,td{{padding:13px;border-bottom:1px solid var(--line);vertical-align:top}}
thead th{{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.8px}}tbody th{{font-weight:600}}tbody tr:nth-child(even){{background:#202832}}
.state{{display:inline-block;font-weight:700;font-size:12px;letter-spacing:.5px;white-space:nowrap}}.pass{{color:var(--ok)}}.fail,.error{{color:var(--bad)}}.not-run{{color:var(--muted)}}
a{{color:var(--accent);text-underline-offset:3px}}a:focus-visible,.table-scroll:focus-visible,.lab-table:focus-visible,.report-section:focus-visible,main:focus-visible{{outline:2px solid var(--accent);outline-offset:3px}}
.report-section{{margin-top:28px;padding:22px;border:1px solid var(--line);border-radius:12px;background:#151b22;scroll-margin-top:12px;min-width:0}}.report-section h2{{margin:0 0 8px;overflow-wrap:anywhere}}
.report-section:target,tr:target{{outline:2px solid var(--accent);outline-offset:3px}}.jump-link{{margin:8px 0 12px}}.table-scroll{{overflow-x:auto;max-width:100%}}.table-scroll table{{min-width:680px}}
footer{{margin-top:28px;color:var(--muted);font-size:13px}}.back-top{{display:inline-block;margin-top:16px;min-height:24px;padding:4px 0}}
@media(max-width:600px){{main{{padding:22px 12px}}.metrics{{grid-template-columns:repeat(2,minmax(0,1fr))}}.run-grid{{grid-template-columns:1fr}}.report-section{{padding:12px}}th,td{{padding:8px}}}}
</style></head><body><main id="top" tabindex="-1" aria-labelledby="overview-title"><header><div class="eyebrow">FixtureKit Studio / step diagnostics viewer</div>
<div class="hero"><h1 id="overview-title">{html.escape(page_title)}</h1><span class="state {overall}">{overall.upper()}</span></div>
<p>{intro}</p></header>
<div class="metrics">{metrics}</div>{overview}{navigation}{body_sections}
<footer>Local rendering of supplied report data. This viewer does not run tests, verify report provenance, or contact a server. <a class="back-top" href="#top">Back to overview</a></footer>
</main></body></html>"""


def render(report):
    return render_many([report])


def read_any_report(path):
    raw = render_report.read_bounded_file(path, render_report.MAX_BYTES)
    if len(raw) > render_report.MAX_BYTES:
        raise ValueError("report too large")
    return _validate_any(json.loads(raw.decode("utf-8"), object_pairs_hook=render_report.unique_pairs))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Render Studio step-level diagnostics HTML reports")
    parser.add_argument("report", type=Path, nargs="+")
    args = parser.parse_args(argv)
    try:
        if len(args.report) > render_report.MAX_REPORTS:
            raise ValueError("too many reports")
        print(render_many([read_any_report(path) for path in args.report]))
    except (OSError, ValueError, TypeError, RecursionError):
        print("Invalid or unsupported Studio report.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
