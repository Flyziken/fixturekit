# AGENTS.md - fixturekit

IoT FixtureKit (`iot-fixturekit` on PyPI): a local-first, offline Python tool that audits
IoT test fixtures and turns Tuya diagnostics into reviewable fixtures, for Home Assistant
integration authors. See `README.md`, `PROJECT_STATUS.md` and `CONTRIBUTING.md`.

## Setup, build, test (verified commands)

Python >= 3.9, no runtime dependencies (setuptools build).

```bash
PYTHONPATH=src python -m unittest discover -s tests      # 213 tests, ~3 s (passed)
python -m pip install '.[pytest]' pre-commit
python -m pytest integration_tests -q
pre-commit validate-manifest .pre-commit-hooks.yaml
python -m build && python scripts/check_distribution.py dist   # release checks
```

Without `PYTHONPATH=src` the unit tests fail to import the package. CI
(`.github/workflows/tests.yml`) runs the same commands on a Python version matrix;
other workflows cover examples, Studio, locks and releases.

## Layout

- `src/iot_fixturekit/` - package: `cli.py`, `audit.py`, `core.py`, `policy.py`,
  `tuya.py`, `plugwise.py`, `pytest_plugin.py` (pytest11 entry point).
- `tests/` - stdlib `unittest` tests and `golden/` fixtures.
- `integration_tests/` - pytest tests against the installed package.
- `examples/` - optional labs (ci, diff, replay, scenario, studio, ha-lab, network-chaos).
- `scripts/` - release, lock-audit and verification helpers (several have `test_*.py`).
- `requirements/` - pinned candidate/lock files. `docs/` - GitHub Pages site.
- Console scripts: `iot-fixturekit`, `iot-fixture-audit`, `iot-fixture-tuya`.

## Conventions

- Keep stdlib-only core and Python 3.9 compatibility.
- Fixtures and examples must be synthetic; never commit raw device diagnostics,
  private identifiers, `raw/` or `*.private.json` files.
- Do not weaken default audit rules to make a test pass; test accepted and rejected inputs.
- Keep protocol-specific behavior narrowly scoped. Update `CHANGELOG.md` for user-facing changes.
- Do not open autonomous issues/PRs/comments on third-party projects.

## Hard rules

- Never commit secrets, tokens, credentials, `.env` files or private keys.
- Never push to `main`; never force-push; never merge your own PR.
- Work on a branch named `card/<id>` and open the pull request as a **draft**.
- Do not delete or rewrite history; keep changes scoped to the card.
