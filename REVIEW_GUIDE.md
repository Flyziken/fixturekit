# Independent evaluation guide

FixtureKit is experimental. The published Core is 0.1.0a10; the Studio
examples are separate source-checkout tooling. The goal is useful,
reproducible feedback, not endorsements, stars or dependency counts.
No independent evaluation is claimed by the project yet.

For a short maintainer-focused experiment with one existing test, see [PILOT.md](PILOT.md).

## Choose one evaluation

### A. Published Core (approximately five minutes, excluding setup)

Use a new virtual environment and the [current quickstart](QUICKSTART.md).
Install iot-fixturekit==0.1.0a10. Start with the no-checkout audit and
intentional synthetic finding. Try the no-checkout synthetic projection to
verify the explicit policy preserves selected behavior. The Quickstart also includes a
no-checkout synthetic Tuya conversion; try it before cloning anything.
For the longer trial, clone v0.1.0a10 for its versioned examples. Audit
the bundled synthetic Tuya fixture,
convert the synthetic diagnostic, then audit the resulting candidate.
Check that a synthetic sensitive-field finding returns exit 1 and
invalid JSON returns exit 2. Never use actual device diagnostics.

For HTTP fixture maintainers, the [synthetic HAR trial](QUICKSTART.md#check-an-http-archive-without-a-live-device)
checks masked, unmasked and malformed records with expected exits 0, 1
and 2. Compare its selected header/cookie checks with your existing
redactor or lint rules; note relevant additional findings, redundant
checks or false positives. Do not share real captures.

Report whether the output preserves useful test data, which manual
steps it replaces, and whether it fits an existing test workflow.

### B. Recorded Studio demo (no installation)

Open the [recorded demo](https://flyzdev.github.io/fixturekit/studio-demo/).
Inspect the climate and consumer results. Verify that expected
rejections are distinguishable from failed tests. The historical Alpha 8 snapshot contains
36 recorded checks from four first-party reports, not a live run.
If a source checkout and Python 3.9+ are available, run:

    python -m examples.studio.collect_reports --demo --output-dir studio-review

Compare the generated dashboard with the recorded one. This does not
execute engines or install optional dependencies. The offline integrity
verifier is also available:

    python -m examples.studio.verify_collection studio-review

The [extended recorded demo](https://flyzdev.github.io/fixturekit/studio-extended-demo/)
shows 47 first-party hosted Linux checks, including synthetic network pilots.
Its recorded collection can be verified from the source checkout with:

    python -m examples.studio.verify_collection docs/studio-extended-demo

Integrity is not execution provenance or independent acceptance.

For a visual/accessibility review, check the dashboard on a desktop and
a narrow screen, keyboard navigation, visible focus, horizontally
scrollable tables and print preview. In the dashboard, Tab to a report
link and press Enter; the named report section should receive focus.
Tab to its table, use arrow keys to scroll hidden columns, and try
Back to overview. Raw JSON is a separately labeled landing-page link. Record the browser, viewport and
specific issue rather than a generic pass. For a desktop keyboard or
screen-reader review, use the separate [interactive review procedure](examples/studio/ACCESSIBILITY_REVIEW.md).

### Optional extension to B: execute the smaller Studio catalog

If you maintain IoT integration tests and have Git, uv and (on Linux/macOS) a native compiler installed, try
the actual consumer scope in the [Studio guide](examples/studio/README.md#first-live-run-recommended).
Record setup separately from test execution. If setup fails, note the fixed
reason code and whether the [recovery instructions](examples/studio/README.md#recover-from-an-incomplete-studio-run)
helped. The two consumer reports contain 24 expected observations; an
incomplete run is useful feedback, not a passing result.

### C. Technical review

Read [THREAT_MODEL.md](THREAT_MODEL.md), [COMPATIBILITY.md](COMPATIBILITY.md)
and [DISTRIBUTION_REVIEW.md](DISTRIBUTION_REVIEW.md). Identify the exact
source revision under review. Evaluate the documented trust boundaries,
bounded processing, exact-path exceptions, non-disclosing errors and
whether selected fixture data is preserved. If testing source changes,
use a disposable environment; do not confuse them with the published
alpha. The [beta gate](BETA_READINESS.md) remains open.

### D. Built-in TP-Link integration research (optional, advanced)

For integration authors who want to exercise actual device-library and
Home Assistant code without a physical device, see the
[TP-Link research pilot](examples/tplink-lifecycle/README.md).
The scoped stable pilot uses a synthetic loopback plug, Home Assistant
2026.12.0 and published FixtureKit Alpha 9. Both Linux and macOS passed
first-party hosted validation ([run 46953164577](https://github.com/FlyzDev/fixturekit/actions/runs/46953164577)).
On Linux/macOS, with Git, uv and a native compiler available, run from
a trusted current source checkout:

    python3.14 scripts/install_audit_tools.py --output-dir tplink-tools
    PATH="$PWD/tplink-tools/env/bin:$PATH" tplink-tools/env/bin/python scripts/run_tplink_research.py --stable --output-dir tplink-review

The first command requires a trusted Python 3.14 interpreter and pip.
It installs and audits the hash-locked tool environment; the second
uses that environment for the research runner.

Use a new output directory. The runner builds three fixed source wheels,
installs a fresh hash-checked environment, audits the installed
dependencies and runs one switch lifecycle test with seven observations.
This is scoped stable research, not general HA integration support.
Discovery and unrelated platform startup are scoped
out; no physical devices, media or actual diagnostics are needed.
Verify the retained evidence from the same trusted checkout:

    python scripts/verify_tplink_research.py tplink-review --stable --revision "$(git rev-parse HEAD)"

The historical default pre-release research mode remains available.
Inspect execution.json and lifecycle.json; note setup time, whether
the projection preserves sufficient behavioral data, and whether this
would replace manual fixture maintenance. Do not share raw logs, local
paths, source archives or generated wheels. A failed run is useful
feedback, not an accepted result.

### E. Portable offline switch replay (no source checkout)

This preserved historical Alpha 8 bundle is a separate evaluation.
Download the [portable synthetic example](https://flyzdev.github.io/fixturekit/downloads/fixturekit-switch-replay-a8.zip)
and its [SHA-256 checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-switch-replay-a8.zip.sha256).
Review the source and checksum before extracting. Follow the included
README with Python 3.12; installation needs network access but the nine
tests use only local synthetic observations. No Home Assistant is needed.
Report setup time, whether the availability/cached-value distinction is
useful, and whether it fits an existing pytest workflow. This is an
example, not a general device emulator or independent acceptance.

### F. Portable mixed-profile audit (no source checkout)

Download the [mixed-profile starter](https://flyzdev.github.io/fixturekit/downloads/fixturekit-mixed-starter-a9.zip)
and its [SHA-256 checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-mixed-starter-a9.zip.sha256).
Verify the checksum and review the scripts before running them in a
new Python 3.12 virtual environment, following the included README.
Installation needs network access; the audit needs only synthetic files.
Expect four clean groups. In a disposable copy, remove the Shelly
group's policy field from fixturekit.json and rerun: expect exit 1,
three clean files and one MAC finding. Restore the original configuration.
Report whether the explicit groups and policy make a mixed integration
fixture repository easier to maintain. Note setup friction, false
positives and any missing CI behavior. No real diagnostics are needed.

### G. Portable synthetic response replay (no source checkout)

Download the [response replay starter](https://flyzdev.github.io/fixturekit/downloads/fixturekit-response-replay-a9.zip)
and [SHA-256 checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-response-replay-a9.zip.sha256).
Review the archive and follow its README in a disposable Python 3.12
environment. Four tests demonstrate failure recovery, wrong-request
rejection, projection and helper integrity. The session is a test
double, not real HTTP. Report whether adapting this to an existing
consumer would reduce manual fixture maintenance.

## Report useful evidence

For ordinary workflow feedback, use [pilot issue #1](https://github.com/Flyziken/fixturekit/issues/1).
For non-sensitive technical findings use [review issue #2](https://github.com/Flyziken/fixturekit/issues/2).
For suspected vulnerabilities, follow [SECURITY.md](SECURITY.md) and use
private reporting instead. Never post actual credentials, personal
identifiers, device diagnostics or private file paths.

A minimal report can contain:

- Evaluation A, B, C, D, E, F or G; exact version or source revision.
- OS, Python version and browser if relevant.
- Setup time, manual steps avoided, expected and observed behavior.
- Reproduction command and reviewed synthetic sample, if needed.
- Whether you would use it again, and the main reason.

An evaluation can be negative. Partial feedback is welcome. A first-party
rehearsal, a download or a star is not an independent pilot.
