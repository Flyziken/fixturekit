"""Offline HTML viewer for the bundled Lab and compatibility v1 reports. No network or scripts."""
import argparse
import html
import json
import os
import stat
from pathlib import Path
import sys

if __package__:
    from . import compatibility_view as compatibility
    from . import kasa_view, chaos_view, step_diagnostics_view
else:
    import compatibility_view as compatibility
    import kasa_view
    import chaos_view
    import step_diagnostics_view

MAX_BYTES = 65536
MAX_REPORTS = 32
ORDER = ("environment", "contract", "upstream", "integration")
COUNTS = {"contract": 5, "integration": 1}
SCENARIOS = {"climate-recovery": "Climate recovery", "climate-frozen": "Frozen sensor recovery"}
LABELS = {"environment": "Environment", "contract": "Scenario contract",
          "upstream": "Pinned upstream", "integration": "Combined engine test"}
REASONS = {"test-runner-error", "invalid-or-incomplete-report", "stage-execution-failed"}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def validate(report):
    if type(report) is not dict or set(report) != {"schema_version", "scenario", "status", "stages"}:
        raise ValueError("invalid report")
    if type(report["schema_version"]) is not int or report["schema_version"] != 1:
        raise ValueError("unsupported version")
    if type(report["scenario"]) is not str or report["scenario"] not in SCENARIOS or report["status"] not in ("pass", "fail", "error"):
        raise ValueError("invalid scenario or status")
    stages = report["stages"]
    if type(stages) is not list or not 1 <= len(stages) <= len(ORDER):
        raise ValueError("invalid stage count")
    for index, stage in enumerate(stages):
        if type(stage) is not dict or stage.get("name") != ORDER[index]:
            raise ValueError("invalid stage order")
        name = stage["name"]
        status = stage.get("status")
        if status not in ("pass", "fail", "error"):
            raise ValueError("invalid stage status")
        if index < len(stages) - 1 and status != "pass":
            raise ValueError("stage after failure")
        if status == "error":
            if set(stage) != {"name", "status", "reason"} or stage["reason"] not in REASONS:
                raise ValueError("invalid error reason")
        elif name in COUNTS:
            if set(stage) != {"name", "status", "tests", "passed", "failed", "skipped"}:
                raise ValueError("invalid counts")
            values = [stage[k] for k in ("tests", "passed", "failed", "skipped")]
            if any(type(n) is not int or n < 0 or n > COUNTS[name] for n in values):
                raise ValueError("invalid count value")
            if values[0] != COUNTS[name] or sum(values[1:]) != values[0]:
                raise ValueError("inconsistent counts")
            if status == "pass" and values[1] != values[0]:
                raise ValueError("inconsistent pass")
            # A nonzero runner exit may fail even when all testcase records pass.
        elif status != "pass" or set(stage) != {"name", "status"}:
            raise ValueError("invalid setup stage")
    if report["status"] != stages[-1]["status"]:
        raise ValueError("inconsistent overall status")
    if report["status"] == "pass" and len(stages) != len(ORDER):
        raise ValueError("incomplete pass")
    return report


COMPATIBILITY_VIEWS = {"cosa": compatibility, "kasa-energy": kasa_view}


def consumer_view(report):
    name = report["consumer"]
    if type(name) is not str or name not in COMPATIBILITY_VIEWS:
        raise ValueError("unsupported consumer")
    return COMPATIBILITY_VIEWS[name]


def is_chaos(report):
    return type(report) is dict and type(report.get("scenario")) is str and report["scenario"] in chaos_view.CATALOGS


def validate_any(report):
    if step_diagnostics_view.is_step_diagnostics(report):
        return step_diagnostics_view.validate(report)
    if is_chaos(report):
        return chaos_view.validate(report)
    if type(report) is dict and "consumer" in report:
        return consumer_view(report).validate(report)
    return validate(report)


def report_title(report):
    if step_diagnostics_view.is_step_diagnostics(report):
        return step_diagnostics_view.title(report)
    if is_chaos(report):
        return chaos_view.TITLES[report["scenario"]]
    return consumer_view(report).TITLE if "consumer" in report else SCENARIOS[report["scenario"]]


def report_counts(report):
    if step_diagnostics_view.is_step_diagnostics(report):
        return step_diagnostics_view.counts(report)
    if is_chaos(report):
        return chaos_view.counts(report)
    if "consumer" in report:
        return consumer_view(report).counts(report)
    return {k: sum(s.get(k, 0) for s in report["stages"])
            for k in ("tests", "passed", "failed", "skipped")}


def read_bounded_file(path, limit):
    """Read only regular files, with a bounded read and no final symlink."""
    path = Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular report file")
    # POSIX flags also protect against a final-component replacement by a
    # FIFO or symlink between lstat and open. Windows has no equivalent
    # portable no-follow guarantee; trusted local directories are required.
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("expected a regular report file")
        if info.st_size > limit:
            raise ValueError("report too large")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            raw = handle.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("report too large")
        return raw
    finally:
        os.close(fd)


def parse_report(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("report too large")
    return validate_any(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs))


def read_report(path):
    return parse_report(read_bounded_file(path, MAX_BYTES))


def report_section(report, index=1):
    if step_diagnostics_view.is_step_diagnostics(report):
        return step_diagnostics_view.section(report, index, metric_cards)
    if is_chaos(report):
        return chaos_view.section(report, index, metric_cards)
    if "consumer" in report:
        return consumer_view(report).section(report, index, metric_cards)
    validate(report)
    by_name = {stage["name"]: stage for stage in report["stages"]}
    counts = {k: sum(s.get(k, 0) for s in report["stages"])
              for k in ("tests", "passed", "failed", "skipped")}
    rows = []
    for name in ORDER:
        stage = by_name.get(name, {"status": "not-run"})
        status = stage["status"]
        detail = ""
        if "tests" in stage:
            detail = f'{stage["passed"]}/{stage["tests"]} passed · {stage["failed"]} failed · {stage["skipped"]} skipped'
        elif "reason" in stage:
            detail = stage["reason"].replace("-", " ")
        elif status == "pass":
            detail = "Verified"
        else:
            detail = "Not executed"
        rows.append(f'<tr><th scope="row">{LABELS[name]}</th><td><span class="state {status}">{status.upper()}</span></td><td>{html.escape(detail)}</td></tr>')
    overall = report["status"]
    scenario_label = SCENARIOS[report["scenario"]]
    return f"""<section id="run-{index}" class="report-section" tabindex="-1" aria-labelledby="run-title-{index}">
<div class="hero"><h2 id="run-title-{index}">Run {index} · {scenario_label}</h2><span class="state {overall}">{overall.upper()}</span></div>
<div class="metrics">{metric_cards(counts)}</div>
<div class="lab-table" tabindex="0" role="region" aria-label="Run {index} execution stages"><table aria-label="Run {index} execution stages"><thead><tr><th scope="col">Stage</th><th scope="col">Result</th><th scope="col">Details</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
</section>"""


def metric_cards(counts):
    return "".join(f'<div class="metric"><strong>{value}</strong><span>{html.escape(label.title())}</span></div>'
                   for label, value in counts.items())


def attention_details(report):
    """Fixed vocabulary only; callers have validated the report."""
    if step_diagnostics_view.is_step_diagnostics(report):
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
    if is_chaos(report):
        catalog = chaos_view.CATALOGS[report["scenario"]]
        return [f'{catalog[c["id"]]}: {c["status"].upper()}'
                for c in report["cases"] if c["status"] != "pass"]
    if "consumer" in report:
        return [f'{c["case"].replace("-", " ")}: expectation mismatch'
                for c in report["cases"] if not c["matches_expected"]]
    stage = report["stages"][-1]
    label = LABELS[stage["name"]]
    if stage["status"] == "error":
        return [f'{label}: {stage["reason"].replace("-", " ")}']
    if stage["failed"] or stage["skipped"]:
        return [f'{label}: {stage["failed"]} failed, {stage["skipped"]} skipped']
    return [f'{label}: runner failed despite passing recorded checks']


def next_steps(report):
    """Suggest bounded review actions, not diagnoses or automated fixes."""
    if step_diagnostics_view.is_step_diagnostics(report):
        return "Jump to the first failing step to inspect response validation, expectation mismatch, and state transition status without exposing raw payload secrets."
    if is_chaos(report):
        return "Inspect the non-passing loopback checks and the local test output. Reproduce with the same synthetic peer and pinned transport; do not infer a physical-device failure."
    if "consumer" in report:
        return "Compare the observed and expected outcomes in the matrix. Re-run the synthetic regression with the pinned consumer; change the policy or expectation only after reviewing the intended behavior."
    stage = report["stages"][-1]
    if stage["status"] == "error":
        if stage["reason"] == "invalid-or-incomplete-report":
            return "Inspect the local runner output and report completeness. Recreate the report in a new output directory; do not count missing checks as passing."
        if stage["name"] in ("environment", "upstream"):
            return "Check the local setup output, required tools and pinned dependencies before retrying in a new output directory."
        return "Inspect the local execution output for this stage before retrying. Keep unexecuted checks separate from passing checks."
    if not stage["failed"] and not stage["skipped"]:
        return "Inspect the runner exit status and local output; passing recorded checks do not override a failed run."
    return "Review the failed or skipped checks in this stage, then reproduce the same synthetic scenario in a new output directory."


def attention_panel(reports):
    failing = [(i, r) for i, r in enumerate(reports, 1) if r["status"] != "pass"]
    if not failing:
        return ""
    # Errors first, preserving relative input order within each status.
    failing.sort(key=lambda item: item[1]["status"] != "error")
    items = []
    for index, report in failing:
        details = "".join(f"<li>{html.escape(detail)}</li>"
                          for detail in attention_details(report))
        jump = ""
        if step_diagnostics_view.is_step_diagnostics(report) and type(report.get("first_failing_step")) is int:
            step_num = report["first_failing_step"]
            jump = f' · <a href="#run-{index}-step-{step_num}">Jump to Step {step_num}</a>'
        items.append(f'<li><a href="#run-{index}">Run {index} · {report_title(report)}</a>{jump} '
                     f'<span class="state {report["status"]}">{report["status"].upper()}</span>'
                     f'<ul>{details}</ul><p><strong>Suggested next step:</strong> '
                     f'{html.escape(next_steps(report))}</p></li>')
    return ('<aside class="attention" aria-labelledby="attention-title">'
            '<h2 id="attention-title">Needs attention</h2>'
            '<p>Review execution errors first, then failed expectations. '
            'Expected rejections that matched their contract are not listed.</p>'
            '<ul>' + "".join(items) + '</ul></aside>')


def render_many(reports):
    if type(reports) is not list or not 1 <= len(reports) <= MAX_REPORTS:
        raise ValueError("invalid report collection size")
    for report in reports:
        validate_any(report)
    counts = {key: sum(report_counts(report)[key] for report in reports)
              for key in ("tests", "passed", "failed", "skipped")}
    statuses = [report["status"] for report in reports]
    overall = "error" if "error" in statuses else "fail" if "fail" in statuses else "pass"
    sections = "".join(report_section(report, index) for index, report in enumerate(reports, 1))
    if len(reports) > 1:
        sections = sections.replace("</section>", '<a class="back-top" href="#top">Back to overview</a></section>')
    metrics = metric_cards(counts)
    if len(reports) == 1:
        title = report_title(reports[0])
        intro = "Report schema v1 · synthetic observations · no live devices" if "consumer" in reports[0] else "Report schema v1 · synthetic scenario · no live devices"
        navigation = attention_panel(reports)
        single_heading = (
            "Step diagnostics" if step_diagnostics_view.is_step_diagnostics(reports[0])
            else "Fault checks" if is_chaos(reports[0])
            else "Compatibility matrix" if "consumer" in reports[0]
            else "Execution stages"
        )
        sections = sections.replace(f"Run 1 · {html.escape(title)}", single_heading, 1)
        sections = sections.replace(f"Run 1 · {title}", single_heading, 1)
        # Single-report metrics appear only once.
        sections = sections.replace(f'<div class="metrics">{metrics}</div>', "", 1)
    else:
        title = "Studio reports" if any("consumer" in report for report in reports) else "Scenario reports"
        intro = f'{len(reports)} supplied reports · {statuses.count("pass")} passed · {statuses.count("fail")} failed · {statuses.count("error")} errors'
        cards = []
        for index, report in enumerate(reports, 1):
            stats = report_counts(report)
            status = report["status"]
            label = (
                "Step diagnostics" if step_diagnostics_view.is_step_diagnostics(report)
                else "Loopback pilot" if is_chaos(report)
                else "Compatibility" if "consumer" in report
                else "Virtual device lab"
            )
            cards.append(
                f'<li class="run-card"><span class="run-meta">{label}</span>'
                f'<a href="#run-{index}">Run {index} · {report_title(report)}</a>'
                f'<div class="run-bottom"><span>{stats["passed"]}/{stats["tests"]} checks passed</span>'
                f'<span class="state {status}">{status.upper()}</span></div></li>'
            )
        warning = attention_panel(reports)
        navigation = warning + '<nav aria-label="Report navigation"><h2>Runs</h2><ol class="run-grid">' + "".join(cards) + '</ol><p class="muted">Runs follow input order, not verified chronological order. Repeated reports count separately.</p></nav>'
    if overall == "pass":
        verdict = "All supplied reports passed their checks."
    elif overall == "fail":
        verdict = "At least one supplied report failed. Review the details."
    else:
        verdict = "At least one supplied report has an execution error."
    detail = "Checks count recorded test cases; setup errors may leave cases unexecuted."
    overview = f'<div class="overview-note"><strong>{verdict}</strong><p>{detail}</p></div>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>FixtureKit Studio · Local reports</title>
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
.expected{{display:block;font-size:12px;line-height:1.5;color:var(--muted);margin-top:5px;max-width:240px}}.lab-table{{overflow-x:auto;max-width:100%}}
.report-section:target,tr:target{{outline:2px solid var(--accent);outline-offset:3px}}.jump-link{{margin:8px 0 12px}}.table-scroll{{overflow-x:auto;max-width:100%}}.table-scroll table{{min-width:570px}}
footer{{margin-top:28px;color:var(--muted);font-size:13px}}.back-top{{display:inline-block;margin-top:16px;min-height:24px;padding:4px 0}}.scroll-hint{{font-size:13px}}
@media(max-width:600px){{main{{padding:22px 12px}}.metrics{{grid-template-columns:repeat(2,minmax(0,1fr))}}.run-grid{{grid-template-columns:1fr}}.report-section{{padding:12px}}th,td{{padding:8px}}}}
@media(forced-colors:active){{a:focus-visible,.table-scroll:focus-visible,.lab-table:focus-visible,.report-section:focus-visible,main:focus-visible,.report-section:target{{outline-color:Highlight}}}}
@media print{{:root{{color-scheme:light;--bg:#fff;--panel:#fff;--line:#ccc;--text:#111;--muted:#333;--accent:#064a70;--ok:#12613c;--bad:#9b2418}}body,.report-section,tbody tr:nth-child(even){{background:#fff}}main{{max-width:none;padding:0}}body{{font-size:12px;line-height:1.4}}h1{{font-size:28px}}h2{{font-size:17px}}.run-card,.metric{{break-inside:avoid}}.run-card{{padding:8px;gap:4px}}.metrics{{margin:10px 0;gap:8px}}.metric{{padding:8px}}.metric strong{{font-size:22px}}.report-section{{margin-top:14px;padding:12px;break-inside:avoid}}.report-section .hero,h2,thead{{break-after:avoid}}th,td{{padding:6px}}tr{{break-inside:avoid}}.table-scroll,.lab-table{{overflow:visible}}.table-scroll table{{min-width:0}}.back-top,.scroll-hint{{display:none}}}}
</style></head><body><main id="top" tabindex="-1" aria-labelledby="overview-title"><header><div class="eyebrow">FixtureKit Studio / local report viewer</div>
<div class="hero"><h1 id="overview-title">{title}</h1><span class="state {overall}">{overall.upper()}</span></div>
<p>{intro}</p></header>
<div class="metrics">{metrics}</div>{overview}{navigation}{sections}
<footer>Local rendering of supplied report data. This viewer does not run tests, verify report provenance, or contact a server. Expected rejections are matched observations, not device operations. <a class="back-top" href="#top">Back to overview</a></footer>
</main></body></html>"""


def render(report):
    return render_many([report])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, nargs="+")
    args = parser.parse_args(argv)
    try:
        if len(args.report) > MAX_REPORTS:
            raise ValueError("too many reports")
        print(render_many([read_report(path) for path in args.report]))
    except (OSError, ValueError, TypeError, RecursionError):
        print("Invalid or unsupported Studio report.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
