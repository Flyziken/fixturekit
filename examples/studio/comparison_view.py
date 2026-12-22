"""Offline HTML rendering of the internally generated comparison result."""
import html


def render(result, *, demonstration=False):
    """Render a result returned by compare_collections.compare, not arbitrary JSON."""
    e = lambda value: html.escape(str(value), quote=True)
    labels = {
        "unchanged": "Unchanged",
        "regression": "Regression",
        "recovery": "Recovery",
        "new-error": "New execution error",
        "execution-recovered": "Execution recovered",
        "failure-after-error": "Failure after execution error",
        "not-comparable": "Not comparable",
    }
    styles = {"regression": "bad", "new-error": "bad", "failure-after-error": "bad",
              "recovery": "good", "execution-recovered": "good"}
    a, b = result["baseline_totals"], result["current_totals"]
    reports = result["reports"]
    groups = []
    rows = []
    for i, r in enumerate(reports, 1):
        change = r["change"]
        label = labels[change]
        if change == "unchanged" and r["report_data_changed"]:
            label = "Status unchanged; data changed"
        x, y = r["before_counts"], r["after_counts"]
        detail_link = f'<a href="#detail-{i}">{e(r["title"])}</a>' if r["observations"] else e(r["title"])
        rows.append(f'<tr><th scope="row">{detail_link}</th>'
                    f'<td>{e(r["before"].upper())}</td><td>{e(r["after"].upper())}</td>'
                    f'<td class="{styles.get(change, "neutral")}">{e(label)}</td>'
                    f'<td>{x["passed"]}/{x["tests"]} → {y["passed"]}/{y["tests"]}</td></tr>')
        if r["observations"]:
            items = "".join(f'<li><strong>{e(o["id"].replace("-", " "))}</strong> '
                            f'{e(o["before"].upper())} → {e(o["after"].upper())} · '
                            f'<span class="{styles.get(o["change"], "neutral")}">{e(labels[o["change"]])}</span></li>'
                            for o in r["observations"])
            groups.append(f'<section id="detail-{i}" tabindex="-1" aria-labelledby="title-{i}">'
                          f'<h3 id="title-{i}">{e(r["title"])}</h3><ul>{items}</ul>'
                          '<a href="#top">Back to overview</a></section>')
    details = "".join(groups) or "<p>No recorded case or stage status transitions.</p>"
    disclosure = ('<p class="notice"><strong>Authored example.</strong> '
                  'The current collection was modified to show a failure and an error.</p>'
                  if demonstration else "")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>FixtureKit Studio · Collection comparison</title>
<style>
:root{{color-scheme:dark;--bg:#101419;--panel:#191f27;--line:#394452;--text:#eef2f7;--muted:#aebaca;--accent:#92d9ff;--bad:#ffc0b4;--good:#8be3ba}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 system-ui,sans-serif}}main{{max-width:1120px;margin:auto;padding:32px 24px}}h1{{font-size:clamp(28px,5vw,42px);line-height:1.2}}h2{{font-size:22px}}h3{{font-size:18px}}p{{color:var(--muted)}}.eyebrow{{font-size:13px;color:var(--accent);letter-spacing:1px;text-transform:uppercase}}
.cards{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:20px 0}}.card,section{{border:1px solid var(--line);border-radius:10px;background:var(--panel);padding:16px;min-width:0}}.card strong{{display:block;font-size:26px}}.card span{{display:block;color:var(--muted)}}.notice{{border-left:4px solid var(--accent);padding:12px;background:var(--panel);color:var(--text)}}.bad{{color:var(--bad);font-weight:650}}.good{{color:var(--good);font-weight:650}}.neutral{{color:var(--muted)}}a{{color:var(--accent);text-underline-offset:3px}}a:focus-visible,main:focus-visible,section:focus-visible,.scroll:focus-visible{{outline:3px solid var(--accent);outline-offset:3px}}section:target{{outline:2px solid var(--accent)}}.scroll{{overflow-x:auto;max-width:100%;border:1px solid var(--line);border-radius:8px}}table{{border-collapse:collapse;width:100%;min-width:650px;text-align:left}}th,td{{padding:12px;border-bottom:1px solid var(--line);vertical-align:top}}thead th{{color:var(--muted);font-size:13px}}section{{margin:12px 0;scroll-margin-top:12px}}li{{margin:6px 0}}footer{{border-top:1px solid var(--line);margin-top:24px;padding-top:12px;color:var(--muted);font-size:14px}}
@media(max-width:480px){{main{{padding:18px 12px}}.cards{{grid-template-columns:1fr}}}}
@media(forced-colors:active){{a:focus-visible,main:focus-visible,section:focus-visible,.scroll:focus-visible,section:target{{outline-color:Highlight}}}}
@media print{{:root{{color-scheme:light;--bg:#fff;--panel:#fff;--line:#999;--text:#111;--muted:#333;--accent:#064a70;--bad:#9b2418;--good:#12613c}}main{{padding:0}}.scroll{{overflow:visible}}table{{min-width:0}}tr,.card{{break-inside:avoid}}}}
</style></head><body><main id="top" tabindex="-1">
<p class="eyebrow">FixtureKit Studio / offline comparison</p>
<h1>Compare two report collections</h1><p>Scope: {e(result["scope"])} · Both collections verified against the current viewer.</p>{disclosure}
<div class="cards"><div class="card"><span>Baseline · {e(result["baseline_status"].upper())}</span><strong>{a["passed"]}/{a["tests"]}</strong><span>Passed / recorded · {a["failed"]} failed · {a["skipped"]} skipped</span></div><div class="card"><span>Current · {e(result["current_status"].upper())}</span><strong>{b["passed"]}/{b["tests"]}</strong><span>Passed / recorded · {b["failed"]} failed · {b["skipped"]} skipped</span></div></div>
<p>Recorded check totals may differ when setup stops execution. A 0/0 result is not a pass.</p>
<h2>Report changes</h2><p id="table-hint">On narrow screens, focus the table region and use the arrow keys to scroll.</p>
<div class="scroll" role="region" aria-label="Report comparison" aria-describedby="table-hint" tabindex="0"><table aria-label="Report comparison"><thead><tr><th scope="col">Report</th><th scope="col">Baseline</th><th scope="col">Current</th><th scope="col">Transition</th><th scope="col">Passed / recorded</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<h2>Changed observations</h2>{details}
<footer>FixtureKit · Apache-2.0 · Flyz</footer>
</main></body></html>"""
