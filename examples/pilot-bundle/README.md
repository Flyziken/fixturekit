# FixtureKit Early-User Pilot Bundle

Try FixtureKit on your existing JSON device responses or HAR captures in under 5 minutes — without rewriting your fixtures or touching production devices.

## 1. Quick Install (Zero Runtime Dependencies)

Requirements: **Python 3.9+** (Linux, macOS, or Windows).

```bash
# Option A: Install from source (recommended for pilot testing)
git clone -b feat/beta-json-har-studio-diagnostics https://github.com/Flyziken/fixturekit.git
cd fixturekit
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pip install .

# Option B: Run directly without installing
PYTHONPATH=src python3 -m iot_fixturekit.json_import --help
```

## 2. Run Your First JSON Fixture Import (Non-Destructive)

Original JSON files are opened read-only and verified by SHA-256. A separate sidecar manifest defines order, virtual timing, and expectations:

```bash
python -m iot_fixturekit.json_import \
  --manifest examples/pilot-bundle/json-example/fixturekit-scenario.json \
  > json-report.json
```

Exit codes: `0` = pass, `1` = expectation/transition failure, `2` = input/security/replay error.

## 3. Run Your First Offline HAR Replay

```bash
python -m iot_fixturekit.har_replay \
  --manifest examples/pilot-bundle/har-example/har-manifest.json \
  > har-report.json
```

## 4. View Step-Level Diagnostics in Studio

Generate a self-contained offline HTML report (no network requests, no JavaScript):

```bash
python -m examples.studio.step_diagnostics_view json-report.json har-report.json > studio-report.html
```

Open `studio-report.html` in any browser. See [STUDIO_GUIDE.md](STUDIO_GUIDE.md) for details.

## 5. Additional Guides & Templates

- [STUDIO_GUIDE.md](STUDIO_GUIDE.md) — Reading step diagnostics and jumping to the first failing step
- [ANONYMIZING_FIXTURES.md](ANONYMIZING_FIXTURES.md) — Preparing fixture samples safely without leaking tokens or PII
- [KNOWN_LIMITS.md](KNOWN_LIMITS.md) — Current beta scope and explicit boundaries
- [BUG_REPORT_TEMPLATE.md](BUG_REPORT_TEMPLATE.md) — Template for sharing pilot feedback
