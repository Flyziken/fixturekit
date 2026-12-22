# Try FixtureKit in five minutes

FixtureKit is a developer tool that checks local test fixtures and can turn a
Tuya diagnostics download into a fixture to review. No account, cloud service or device access required.

## Choose what you want to do

| Goal | Start here |
| --- | --- |
| Check an existing fixture | [First audit](#first-check-without-a-source-checkout) |
| Check reviewed HTTP archive records | [Synthetic HAR trial](#check-an-http-archive-without-a-live-device) |
| Check a reviewed HAR directory in CI | [One-file setup](examples/ci/README.md#one-file-har-ci-setup-networked-runner) or [vendored helpers](examples/ci/README.md#separate-har-only-audit-alpha-10) |
| Turn a response into a small regression fixture | [First projection](#project-a-synthetic-response-without-cloning) |
| Check several fixture formats in CI | [Mixed-profile starter ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-mixed-starter-a9.zip) |
| Test failure and recovery without a device | [Response replay starter ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-response-replay-a9.zip) |
| Author a virtual-time regression with an optional GUI | [Scenario Preview P2](#try-a-virtual-time-scenario-without-cloning) |
| Explore results without installing anything | [Recorded Studio demo](https://flyzdev.github.io/fixturekit/studio-demo/) |

## First check without a source checkout

Use a new empty directory with Python 3.9+ installed. On macOS/Linux,
create and activate a virtual environment using the Python 3 executable:

    python3 -m venv .venv
    . .venv/bin/activate

On Windows PowerShell, use the Python launcher (or `python` if the launcher is unavailable) and the environment's Python
executable directly (activation is not required):

    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install iot-fixturekit==0.1.0a10

On macOS/Linux, in the activated environment:

    python -m pip install iot-fixturekit==0.1.0a10

Create a harmless synthetic file and audit it:

    python -c "import json; f=open('fixturekit-demo.json','x',encoding='utf-8'); json.dump({'temperature':21},f); f.close()"
    iot-fixture-audit fixturekit-demo.json

On PowerShell without activation, use `.\.venv\Scripts\python.exe` in
place of `python` and `.\.venv\Scripts\iot-fixture-audit.exe` in place
of `iot-fixture-audit`. The same applies to the remaining commands below.

Expected result: `{"file_index": 1, "findings": []}` and exit 0.
Try an intentionally synthetic finding:

    python -c "import json; f=open('fixturekit-finding.json','x',encoding='utf-8'); json.dump({'password':'SYNTHETIC_ONLY'},f); f.close()"
    iot-fixture-audit fixturekit-finding.json

Expected: `sensitive-field`, exit 1. The synthetic value itself is not
printed. The file-creation commands refuse to replace existing files;
use a fresh directory on a second attempt. No Git, uv or Home Assistant
required for this first check.

## Check an HTTP archive without a live device

With published Alpha 10 installed above, save this wholly synthetic
example as `har_demo.py`. No capture, device, account or HTTP client is used.
The example writes temporary HAR-shaped records and checks the actual CLI.

```python
import json
import subprocess
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "demo.HAR"
    for label, value, expected, rules in (
        ("masked", "<redacted>", 0, []),
        ("unmasked", "DEMO_VALUE", 1,
         ["har-sensitive-header", "har-unmasked-cookie"]),
    ):
        document = {"log": {"entries": [{
            "request": {"headers": [{"name": "Authorization", "value": value}]},
            "response": {"cookies": [{"name": "demo", "value": value}]},
        }]}}
        path.write_text(json.dumps(document), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "iot_fixturekit.audit", str(path)],
            capture_output=True, text=True, check=False,
        )
        report = json.loads(result.stdout)
        assert result.returncode == expected
        assert sorted(row["rule"] for row in report["findings"]) == rules
        assert "DEMO_VALUE" not in result.stdout + result.stderr
        print(label, "matched expected exit", expected)
    path.write_text('{"log":{"entries":[{"request":null}]}}', encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "iot_fixturekit.audit", str(path)],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 2
    assert json.loads(result.stdout)["error"] == "unreadable-or-invalid"
    print("malformed matched expected exit 2")
```

Run `python har_demo.py` using the same environment (on Windows without
activation, use `.\.venv\Scripts\python.exe har_demo.py`). Expect three
matching outcomes: masked passes, unmasked fails with two fixed rule IDs,
malformed fails as invalid input. Use synthetic captures in a shared trial.

For a reviewed HAR-only directory in an existing repository, copy the
[one-file workflow](examples/ci/fixture-audit-har-single.yml) to
`.github/workflows/fixture-audit-har.yml` and place only reviewed fixtures
under `tests/fixtures/har/`. The job runs on matching pull requests or
can be dispatched manually once available on the default branch. It uses
separate checkouts, a fixed helper commit and the hash-pinned Alpha 10
wheel. GitHub and PyPI access are required. See the
[one-file instructions](examples/ci/README.md#one-file-har-ci-setup-networked-runner).

For local execution or vendored helper code, use the
[three-file alternative](examples/ci/README.md#separate-har-only-audit-alpha-10).
Both options select `.har` files case-insensitively and emit aggregate JSON
counts; the vendored helper also supports optional JUnit XML output.
These examples are source-repository files added after the immutable
Alpha 10 tag, not installed Core commands. Choose only one CI variant.
Keep existing JSON/XML jobs and redaction unchanged; review fixtures locally
before committing.

## Project a synthetic response without cloning

After installing Alpha 10 above, save the following as project_demo.py
in the same new directory. This is a fully local example: the input is
synthetic and the explicit policy retains only a boolean and bounded number.

```python
import json
from pathlib import Path
from iot_fixturekit import build_fixture
from iot_fixturekit.audit import audit_json

raw = {"on": True, "power_w": 42.5, "note": "synthetic extra field"}
policy = {
    "type": "object",
    "fields": {
        "on": {"type": "boolean"},
        "power_w": {"type": "number", "min": 0, "max": 5000},
    },
}

fixture = build_fixture(raw, policy, profile="demo")
assert fixture["data"] == {"on": True, "power_w": 42.5}
assert audit_json(fixture) == []
with Path("projected-demo.json").open("x", encoding="utf-8") as output:
    json.dump(fixture, output, indent=2)
    output.write("\n")
print("Synthetic fixture created; review projected-demo.json")
```

Run:

    python project_demo.py
    iot-fixture-audit projected-demo.json

Expect exit 0 and a versioned fixture containing only the two selected
fields. On Windows use the environment executables described above.
The script refuses to overwrite an existing output. Try a fresh directory
with power_w set to -1 or "42.5": projection rejects the invalid value
instead of coercing it. In your own regression test, adapt the policy and
assert the behavior you intend to preserve.

## Try Tuya conversion without cloning

In the same new directory and installed environment, create a minimal
synthetic diagnostic and a new output directory:

    python -c "import json; f=open('fixturekit-tuya-demo.json','x',encoding='utf-8'); json.dump({'data':{'category':'cz','product_id':'DemoPlug01','online':True,'status':{'switch_1':True},'function':{},'status_range':{}}},f); f.close()"
    python -c "from pathlib import Path; Path('fixturekit-review').mkdir()"
    iot-fixture-tuya fixturekit-tuya-demo.json --output-dir fixturekit-review
    iot-fixture-audit --profile tuya fixturekit-review/cz_DemoPlug01.json

On PowerShell without activation, use the environment's Python executable
and the full paths to `iot-fixture-tuya.exe` and
`iot-fixture-audit.exe` under `.venv\Scripts` instead of the bare commands. The audit should report no findings.
Open the generated JSON: the synthetic switch state is preserved.
The converter reports `candidate-written` with `manual_review_required`;
a second conversion into the same directory returns exit 2 rather than
overwriting the candidate. Review every field before sharing real data.

## Try a virtual-time scenario without cloning

Download [Scenario Preview P2](https://flyzdev.github.io/fixturekit/downloads/fixturekit-scenario-preview-p2.zip)
and its [SHA-256 checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-scenario-preview-p2.zip.sha256).
Verify the ZIP before extracting to a new directory. On macOS/Linux, from the download directory:

    shasum -a 256 -c fixturekit-scenario-preview-p2.zip.sha256

On Windows PowerShell, compare the output of the following commands (the first
64 hexadecimal characters must match):

    (Get-FileHash .\fixturekit-scenario-preview-p2.zip -Algorithm SHA256).Hash
    Get-Content .\fixturekit-scenario-preview-p2.zip.sha256

From the extracted directory, use a separate Python 3.12 environment (not the
Core-only environment above). On macOS/Linux:

    python3.12 -m venv .venv
    .venv/bin/python -m pip install --require-hashes --only-binary=:all: -r examples/scenario/requirements-offline.txt
    .venv/bin/python -m examples.scenario.offline_regression --manifest examples/scenario/climate-timed.json

On Windows PowerShell:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r examples/scenario/requirements-offline.txt
    .\.venv\Scripts\python.exe -m examples.scenario.offline_regression --manifest examples/scenario/climate-timed.json

Expect `status: pass`, four observations and `virtual_elapsed_ms: 31000`
(exit 0). The virtual clock advances without sleeping. Setup needs package
access; the scenario itself needs no device, network service or Home Assistant.

To see a failure, make a new copy of the manifest and change only the last
`expected.temperature` from `23` to `24`. Run the same command with the copy's
path instead. Expect `status: fail`, one `values_changed` difference and exit 1.
Restore the expectation and rerun for a pass. An invalid manifest gives exit 2.

With Tk installed, launch `python -m examples.scenario.editor` using the same
virtual environment's Python executable. Open `examples/scenario/climate-timed.json`,
select the last row, change Expected temp. to 24, choose Update, then Run.
Save new writes a separate file; P2 warns before discarding unsaved changes.
The editor is optional; the CLI above does not require Tk.

[Setup](examples/scenario/PORTABLE.md) ·
[Voluntary maintainer trial](PILOT.md#try-one-virtual-time-regression).
P2 is a source bundle. The earlier P1 archive remains available for pinned
consumers.

## Continue with bundled examples

To try projection and conversion on the versioned synthetic fixtures,
clone the public source at the release tag:

    git clone --branch v0.1.0a10 https://github.com/FlyzDev/fixturekit.git
    cd fixturekit

Keep using the environment where you installed Alpha 10. On Windows,
if using explicit executable paths, point to that environment's original
location after changing directories, or activate the environment first.
The detached-HEAD notice from cloning a release tag is expected.
The immutable Alpha 8 archives/tag retain some pre-publication Alpha 7 references;
use the current [quickstart](https://github.com/FlyzDev/fixturekit/blob/main/QUICKSTART.md)
for the corrected install version. The release artifacts are not replaced.

## Alternatively, install from source (skip the published-package install)

From a checkout of https://github.com/FlyzDev/fixturekit on macOS/Linux:

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install '.[pytest]'

Windows: create the environment with py -m venv .venv and activate
with the appropriate script under .venv/Scripts.
Install the released package instead if you do not need a source checkout.

## First successful check

    iot-fixture-audit --profile tuya examples/synthetic-tuya-fixture.json

Exit 0 means no findings.

## Choose a profile

| Workflow | Profile | Input | Synthetic pilot |
| --- | --- | --- | --- |
| General heuristic checks | generic | JSON, HAR, UTF-8 text | examples/synthetic-tuya-fixture.json |
| Tuya device handlers | tuya | JSON | [Tuya](examples/pilot/TUYA.md) |
| Somfy Overkiz | overkiz | JSON | [Overkiz](examples/pilot/OVERKIZ.md) |
| Kasa/Tapo pairing fields | kasa | JSON | [Kasa](examples/pilot/KASA.md) |
| PyISYox SSL response | pyisyox | JSON | [PyISYox](examples/pilot/PYISYOX.md) |
| Plugwise placeholders | plugwise | XML | [Plugwise](examples/pilot/PLUGWISE.md) |

Try the new profiles with the checked-in synthetic samples:

    iot-fixture-audit --profile kasa examples/pilot/kasa-style-fixture.json
    iot-fixture-audit --profile pyisyox examples/pilot/pyisyox-style-response.json
    iot-fixture-audit --profile plugwise examples/pilot/plugwise-style-domain.xml

Use a separate invocation for each profile. Exit 1 indicates findings;
exit 2 means an unreadable/invalid input or policy. Use these profiles next to
your existing redactors. Plugwise is XML-only.

## Convert a synthetic diagnostic

    python -c "from pathlib import Path; Path('raw/review').mkdir(parents=True, exist_ok=True)"
    iot-fixture-tuya examples/synthetic-tuya-diagnostics.json --output-dir raw/review
    iot-fixture-audit --profile tuya raw/review/cz_DemoPlug01.json

Review every field before sharing any real diagnostic. Never commit raw inputs.
The converter refuses to overwrite existing files.

## Recover from common errors

| Result | Check and recover locally |
| --- | --- |
| Audit exit 1, findings | Review rule IDs and the 1-based file_index. Line 0 denotes a structural finding. Correct the synthetic fixture and re-run. |
| Audit exit 2, unreadable-or-invalid | Check file existence, permissions, supported format/profile, UTF-8, JSON syntax, duplicate keys and documented limits. |
| Tuya exit 2, invalid-or-unwritable | Check input shape, writable existing output directory, bounds and filename collision. Use a new review directory for each attempt. |
| Tuya exit 0, candidate-written | Inspect every field and re-audit. Manual review is still required. |

The fixed statuses intentionally omit private filenames and input values.
These are possible causes, not precise diagnoses. Do not post real
diagnostics or private paths.

## Add a check to your own tests

In your activated project environment, install the published optional pytest extra:

    python -m pip install "iot-fixturekit[pytest]==0.1.0a10"

The plugin is discovered automatically. For a standalone synthetic trial,
save this as `test_fixture.py` in a new empty directory (no checkout required):

```python
import json

def test_device_fixture(iot_fixture_check, tmp_path):
    path = tmp_path / "synthetic.json"
    path.write_text(json.dumps({"temperature": 21}), encoding="utf-8")
    iot_fixture_check(path)
```

Run `python -m pytest -q test_fixture.py`; expect one passing test.
Replacing the synthetic payload with `{"password": "SYNTHETIC_ONLY"}`
should fail with `fixture audit findings: sensitive-field`. Do not use
real credentials or pytest options that expose local variables.

For your own existing reviewed fixture:

```python
def test_device_fixture(iot_fixture_check):
    iot_fixture_check("tests/fixtures/device.json", profile="tuya")
```

Select the profile for your fixture workflow; use generic for unsupported formats. An explicit JSON policy can permit
a known synthetic MAC placeholder at one specific field (see examples/pilot).
Do not copy real identifiers into policies.

## Check fixtures before committing

In your existing Git repository, install pre-commit in your activated
Python environment:

    python -m pip install pre-commit

Merge the following hook into your existing `.pre-commit-config.yaml`
(do not replace other hooks):

```yaml
repos:
  - repo: https://github.com/FlyzDev/fixturekit
    rev: v0.1.0a10
    hooks:
      - id: iot-fixture-audit
```

The first run downloads and installs the pinned hook in its own
environment. Its default file selection covers supported text files
under fixtures/ and golden/ directories. For a reviewed synthetic
file already tracked or staged by Git, run:

    pre-commit run iot-fixture-audit --files fixtures/synthetic.json

Use the actual path to your reviewed fixture. A clean file passes;
a finding or invalid JSON fails; a path outside the configured scope
is skipped, not audited. Restrict the scope further if necessary.
Review the result locally. If satisfied, use `pre-commit install`
to enable the configured hooks for future commits, following your
repository's existing hook conventions. Do not stage real sensitive
diagnostics to test this workflow.

### Include mixed-case fixture extensions with Alpha 9

The published `v0.1.0a9` hook selects lowercase extensions only. For
example, `fixtures/device.JSON` is skipped by default, even though the
CLI supports it. To audit mixed-case extensions with the published tag,
add this override to the hook in your existing configuration:

```yaml
repos:
  - repo: https://github.com/FlyzDev/fixturekit
    rev: v0.1.0a9
    hooks:
      - id: iot-fixture-audit
        files: '(^|/)(fixtures|golden)/.*\.(?i:json|har|xml|jsonl|log|txt)$'
```

This changes extension matching only; directory names and other selection
filters remain unchanged. Test the selection with a tracked synthetic
file such as `fixtures/device.JSON`. A skipped hook is not an audit pass.
Alpha 10 includes the corrected default; the override is only needed for Alpha 9.

### Separate profiles in a mixed fixture repository

The default hook uses the generic audit. If your project has distinct
fixture formats, configure disjoint paths and profiles rather than
applying a device-specific profile to the entire fixture tree.

```yaml
repos:
  - repo: https://github.com/FlyzDev/fixturekit
    rev: v0.1.0a10
    hooks:
      - id: iot-fixture-audit
        alias: fixture-generic
        name: Generic fixtures
        files: '^tests/fixtures/general/.*\.(?i:json)$'
      - id: iot-fixture-audit
        alias: fixture-tuya
        name: Tuya fixtures
        files: '^tests/fixtures/tuya/.*\.(?i:json)$'
        args: [--profile, tuya]
      - id: iot-fixture-audit
        alias: fixture-plugwise
        name: Plugwise fixtures
        files: '^tests/fixtures/plugwise/.*\.(?i:xml)$'
        args: [--profile, plugwise]
```

Adapt these paths to your reviewed fixtures. Explicit patterns replace
the default selection for these hooks. Extension matching is case-insensitive;
directory matching remains case-sensitive. Other directories are not covered
by this example; do not assume an unlisted file was audited.

    pre-commit run --all-files
    pre-commit run fixture-tuya --files tests/fixtures/tuya/sample.json

For a synthetic trial, use a general JSON sample, the checked-in Tuya
fixture and the Plugwise sample from the profile table. An empty Tuya
object fails the Tuya shape rule; the other two hooks skip that file
when run against it alone. Aliases let you select the intended profile.

## Add a CI check

Copy the [hash-pinned GitHub Actions template](examples/ci/README.md) to your
repository. Audit locally before committing; CI cannot undo a disclosure.

## Tell us whether it helped

Try only synthetic or explicitly authorized inputs. Report the workflow,
expected behavior, rule IDs, Python version, and a minimal synthetic sample.
Do not attach actual device diagnostics or private identifiers. For a suspected
security issue, follow SECURITY.md rather than a public issue.

See the [independent evaluation guide](REVIEW_GUIDE.md) for optional
workflow, Studio and technical review paths.

Useful pilot feedback: setup time, number of manual operations avoided,
false positives, missed checks, and whether the existing tests still pass.

## Optional Studio trial (source checkout only)

Inspect the [recorded Studio demo](https://flyzdev.github.io/fixturekit/studio-demo/) before installing anything. It contains four synthetic reports from a completed first-party CI run.

From a trusted current source checkout, reproduce the recorded dashboard
using Python 3.9+ alone, without optional dependencies or network access
after checkout:

    python -m examples.studio.collect_reports --demo --output-dir studio-demo-local

Open `studio-demo-local/dashboard.html`. This command collects the recorded
reports. Use `--scope consumers` or `--scope climate`
to collect only those recorded reports. Choose a new output directory.
On Windows, use the Python launcher or executable available on your PATH.

The published alpha wheel installs the core CLI and optional pytest
integration. Studio runs from a source checkout. For the Studio runner,
clone the trusted main-branch source separately from the release-tag
checkout above. With Git and uv installed (and a native compiler for
the default Linux/macOS HA candidate mode), run from that checkout:

    python3 -m examples.studio.run_all --check --scope consumers
    python3 -m examples.studio.run_all --scope consumers --output-dir studio-first-run

Open `studio-first-run/collection/dashboard.html` after a successful run.
The consumer scope performs 24 fixed synthetic observations on Linux, macOS
and native Windows. On Linux/macOS, omit `--scope consumers` to run the full
four-report catalog (36 checks). The pinned Home Assistant climate lab needs
Unix-only modules and is not supported on native Windows.
Setup downloads public dependencies and pinned source; no real devices
are required. Use a new output directory. See
[Studio's instructions](examples/studio/README.md).
