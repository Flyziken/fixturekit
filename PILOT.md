# Try FixtureKit in one existing integration test

A small, voluntary evaluation for integration maintainers. Keep your existing
redactor, parser tests and CI. No dependency adoption or upstream PR is needed.
Use a disposable branch and wholly synthetic data. Stop if the test adds no value.

## 1. Pick a real maintenance problem

| Problem | Small experiment |
| --- | --- |
| HTTP fixture headers or cookies need a second check | [Three-outcome synthetic HAR trial](QUICKSTART.md#check-an-http-archive-without-a-live-device), using Alpha 10. |
| Reviewed fixtures need a second check | Run the mixed-profile starter; adapt one group in a disposable branch. |
| Response shapes drift | Add an explicit projection to one existing parser regression. |
| Recovery is hard to reproduce | Try the response replay starter at your existing mock boundary. |
| Cache expiry or outage timing is hard to reproduce | [Try one virtual-time regression](#try-one-virtual-time-regression). |
| CI reports are difficult to compare | Open the authored Studio comparison; no installation needed. |

- [Mixed-profile starter](https://flyzdev.github.io/fixturekit/downloads/fixturekit-mixed-starter-a9.zip) ([SHA-256](https://flyzdev.github.io/fixturekit/downloads/fixturekit-mixed-starter-a9.zip.sha256))
- [Response replay starter](https://flyzdev.github.io/fixturekit/downloads/fixturekit-response-replay-a9.zip) ([SHA-256](https://flyzdev.github.io/fixturekit/downloads/fixturekit-response-replay-a9.zip.sha256))
- [Studio comparison](https://flyzdev.github.io/fixturekit/studio-attention-demo/comparison.html) (authored, not a real regression)

Verify downloads and read their README before running. The starters use published
Alpha 9 and Python 3.12. Installation requires package access.

## 2. A concrete five-minute XML example

If you maintain XML fixtures, try an extra structural placeholder check.
This reproduces a narrow finding from the historical first-party
[Plugwise pilot](examples/pilot/PLUGWISE.md); it does not claim an upstream
bug still exists. No Plugwise or Home Assistant installation is required.

In a new empty directory, use a disposable virtual environment. On macOS/Linux:

    python3 -m venv .venv
    .venv/bin/python -m pip install iot-fixturekit==0.1.0a10

On Windows PowerShell (use `python` if the `py` launcher is unavailable):

    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install iot-fixturekit==0.1.0a10

Neither setup requires shell activation or changes to your existing environment.

Save this as pilot_xml.py:

    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "synthetic.xml"
        for value, expected in (("abcdefgh", 0), ("abcdefgh-extra", 1)):
            p.write_text(f"<domain><short_id>{value}</short_id></domain>", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "iot_fixturekit.audit", "--profile", "plugwise", str(p)],
                capture_output=True, text=True, check=False,
            )
            assert result.returncode == expected, result.returncode
        print("Both expected outcomes matched")

Run the saved script with the same environment's Python:

    .venv/bin/python pilot_xml.py

On Windows PowerShell:

    .\.venv\Scripts\python.exe pilot_xml.py

Expect `Both expected outcomes matched`. The synthetic suffix must be rejected,
while the documented placeholder passes. This is one selected XML field,
not a complete scanner. Existing device-specific checks still matter.

See [three concrete maintainer evaluations](examples/pilot/MAINTAINER_EVALUATIONS.md) for scoped Overkiz, PyISYox and Tuya examples. These are first-party rehearsals, not endorsements.

For the prioritized Tuya contributor workflow, download the [portable Tuya starter ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-tuya-contributor-a9.zip) ([SHA-256](https://flyzdev.github.io/fixturekit/downloads/fixturekit-tuya-contributor-a9.zip.sha256)), or try the [single-command preparation helper](examples/tuya-contributor/README.md), which keeps the four existing upstream media/alarm mask requirements.

[Tuya maintainer trial](examples/tuya-contributor/MAINTAINER_TRIAL.md): compare the helper with the current manual workflow and tell us whether the dependency is worthwhile.

### Try one virtual-time regression

Follow the [P2 quickstart](QUICKSTART.md#try-a-virtual-time-scenario-without-cloning)
to run the bundled climate sequence, deliberately change one expectation and
restore it. Compare this timeline with one hand-written test you already maintain:
are the response and expectation fields easier to inspect, and does virtual
time remove any sleeps or clock mocking? Record setup time and any steps saved
or added. Keep your existing parser and transport tests.

The [Cosa example](examples/diff/cosa/README.md) demonstrates a trusted Python
callback with a real coordinator; the separate [first-party Cosa CI](https://github.com/FlyzDev/cosa-ha/tree/131ac9d2c2cdc2dc00611ad317783613389d9035/scenario_tests)
uses the historical P1 runner. P2 corrects editor data-loss behavior; it does
not replace actual device or HA entity lifecycle tests. No independent adoption
is implied. Synthetic input only; no device credentials or raw captures.

## 3. Compare against your existing workflow

For one synthetic fixture or mock sequence, record the original test outcome,
the additional FixtureKit outcome, setup time, and maintenance cost.
An extra finding is useful only if it is relevant; a false positive or
redundant check is a valid negative result. Do not remove existing safeguards.
Do not share real fixtures, credentials, identifiers, local paths or raw logs.

## 4. Report back (even if it did not help)

Use [pilot issue #1](https://github.com/Flyziken/fixturekit/issues/1) or the
[pilot feedback template](https://github.com/Flyziken/fixturekit/issues/new?template=pilot-feedback.md).
A useful response contains:

    Workflow:
    FixtureKit version:
    Environment:
    Original test outcome:
    Additional outcome:
    Time / manual steps:
    Would keep it? Why or why not?

No project name or endorsement is required. For suspected security issues
use [private reporting](https://github.com/FlyzDev/fixturekit/security/advisories/new).
A clean audit does not certify privacy. First-party evidence is not adoption.
For a deeper review, see [REVIEW_GUIDE.md](REVIEW_GUIDE.md).
