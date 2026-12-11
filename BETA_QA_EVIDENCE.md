# Beta Readiness & QA Evidence

Branch: `feat/beta-json-har-studio-diagnostics` (commit `d965f77` + this QA record)  
Date: 2026-12-11

## 1. Scope Implemented

- **Work Package A — Non-destructive JSON import** (`src/iot_fixturekit/json_import.py`, `tests/test_json_import.py`)
- **Work Package B — HAR migration & offline replay** (`src/iot_fixturekit/har_replay.py`, `tests/test_har_replay.py`)
- **Work Package C — Unified step diagnostics & Studio integration** (`src/iot_fixturekit/diagnostics.py`, `examples/studio/step_diagnostics_view.py`, `examples/studio/render_report.py`, `examples/scenario/step_diagnostics.py`, `examples/scenario/editor.py`, `examples/studio/test_step_diagnostics_view.py`)
- **Work Package D — First-party Home Assistant integration examples** (`examples/integrations/test_real_integrations.py`, `examples/integrations/README.md` — explicitly disclosed as first-party `cosa-ha` and `tapo-s200b-h200-homeassistant`, not independent third-party adoption)
- **Work Package F — Early-user pilot bundle** (`examples/pilot-bundle/`)

## 2. Observed Verification Matrix

| Check | Platform / Python | Result | Notes |
| --- | --- | --- | --- |
| Full `tests/` suite (227 tests) | macOS Python 3.9.6 | PASS (227/227) | Includes `test_json_import` (9) and `test_har_replay` (5) |
| `test_json_import` + `test_har_replay` + `test_check_distribution` (20 tests) | macOS Python 3.12.14 | PASS (20/20) | Clean pass |
| `test_json_import` + `test_har_replay` + `test_step_diagnostics_view` + `test_render_report` (34 tests) | Windows Python 3.14.3 | PASS (34/34) | Native Windows path & symlink handling verified |
| `test_json_import` + `test_har_replay` (14 tests) | Windows Python 3.11 | PASS (14/14) | Clean pass |
| Studio `test_step_diagnostics_view` + `test_render_report` (20 tests) | macOS Python 3.9.6 | PASS (20/20) | Backwards compatibility with legacy reports verified |
| Real integrations `test_real_integrations.py` (2 tests) | macOS Python 3.12.14 | PASS (2/2) | Tapo `event_parser.normalize_event` + Cosa `api.parse_endpoint` |
| Pilot bundle E2E (`json_import` + `har_replay` + `render_report`) | macOS Python 3.9.6 | PASS | Exited 0 and generated Studio HTML |

## 3. Observed Gaps / Open Gates

1. **Linux & full GitHub Actions matrix**: Not yet executed in hosted CI; open a draft/ready PR from `feat/beta-json-har-studio-diagnostics` to run all Linux/macOS/Windows workflows.
2. **macOS Python 3.11 FIFO timeout**: Under concurrent external-disk load, `test_fifo_cli_rejection_without_writer_or_disclosure` hit its 5s subprocess timeout on macOS Python 3.11 (226/227 passed).
3. **`desktop-2080` worker**: Unreachable (`HEAVY_WAKE_TIMEOUT`); Windows QA was executed directly on the local Windows host (Python 3.11 & 3.14) instead.
4. **Published artifacts preserved**: Existing `0.1.0a10`, `P1`, and `P2` archives and checksums were not modified.

## 4. Beta Decision

- **Pilot Trial Ready**: YES — `feat/beta-json-har-studio-diagnostics` is ready for early-user pilot testing (`examples/pilot-bundle/`) without modifying existing fixtures.
- **Public PyPI Beta (`0.1.0b1`)**: HOLD pending hosted GitHub Actions CI matrix pass on the PR.
