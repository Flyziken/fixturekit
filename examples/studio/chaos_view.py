"""Strict report contract for the optional loopback network pilot."""

IDENTITY = "network-chaos"
TITLE = "Loopback network chaos"
CASES = {
    "latency": "Latency and recovery",
    "read-timeout": "Read timeout and recovery",
    "disconnect": "Disconnect and recovery",
}
KASA_IDENTITY = "kasa-network"
KASA_CASES = {
    "latency": "Latency and recovery",
    "read-timeout": "Read timeout and recovery",
    "disconnect": "Disconnect and recovery",
    "retry-recovery": "Automatic retry and recovery",
    "retry-exhausted": "Retry exhaustion and later recovery",
}
HA_IDENTITY = "ha-network"
HA_CASES = {
    "timeout-availability": "Timeout, availability and recovery",
    "disconnect-availability": "Disconnect, availability and recovery",
    "scheduled-state-unload": "Scheduled state recovery and entity unload",
}
CATALOGS = {IDENTITY: CASES, KASA_IDENTITY: KASA_CASES, HA_IDENTITY: HA_CASES}
TITLES = {IDENTITY: TITLE, KASA_IDENTITY: "Kasa transport resilience",
          HA_IDENTITY: "Home Assistant coordinator resilience"}
EXIT = {"pass": 0, "fail": 1, "error": 2}


def validate(report):
    if type(report) is not dict or set(report) != {"schema_version", "scenario", "status", "cases"}:
        raise ValueError("invalid network report")
    if type(report["schema_version"]) is not int or report["schema_version"] != 1 or type(report["scenario"]) is not str or report["scenario"] not in CATALOGS:
        raise ValueError("invalid network identity or version")
    catalog = CATALOGS[report["scenario"]]
    cases = report["cases"]
    if type(cases) is not list or len(cases) != len(catalog):
        raise ValueError("invalid network case count")
    for case, identity in zip(cases, catalog):
        if (type(case) is not dict or set(case) != {"id", "status"}
                or case["id"] != identity or type(case["status"]) is not str
                or case["status"] not in EXIT):
            raise ValueError("invalid network case")
    if report["status"] != max((case["status"] for case in cases), key=EXIT.__getitem__):
        raise ValueError("inconsistent network status")
    return report


def counts(report):
    statuses = [case["status"] for case in validate(report)["cases"]]
    return {"tests": len(statuses), "passed": statuses.count("pass"),
            "failed": statuses.count("fail") + statuses.count("error"), "skipped": 0}


def section(report, index, metric_cards):
    validate(report)
    catalog = CATALOGS[report["scenario"]]
    title = TITLES[report["scenario"]]
    is_kasa = report["scenario"] == KASA_IDENTITY
    is_ha = report["scenario"] == HA_IDENTITY
    rows = "".join(
        f'<tr><th scope="row">{catalog[case["id"]]}</th><td><span class="state {case["status"]}">{case["status"].upper()}</span></td></tr>'
        for case in report["cases"])
    status = report["status"]
    label = f"Run {index} " + ("Kasa transport checks" if is_kasa else "loopback fault checks")
    note = ("Pinned python-kasa legacy TCP transport against a synthetic loopback peer."
            if is_kasa else "Synthetic HTTP client on loopback only.")
    if is_ha:
        label = f"Run {index} Home Assistant coordinator checks"
        note = "Real Home Assistant coordinator and synthetic Kasa update adapter on loopback."
    return f"""<section id="run-{index}" class="report-section" tabindex="-1" aria-labelledby="run-title-{index}">
<div class="hero"><h2 id="run-title-{index}">Run {index} · {title}</h2><span class="state {status}">{status.upper()}</span></div>
<p>{note} Execution errors count as non-passing checks.</p>
<div class="metrics">{metric_cards(counts(report))}</div>
<div class="lab-table" tabindex="0" role="region" aria-label="{label}"><table aria-label="{label}"><thead><tr><th scope="col">Fault and recovery</th><th scope="col">Result</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>"""
