# Beta Readiness & QA Evidence (Stabilization & Exact-Head Acceptance)

Branch: `feat/beta-json-har-studio-diagnostics` (PR #23)  
Date: 2026-12-11

## 1. Root Causes Identified & Resolved from PR #23 Initial CI

1. **P1/P2 Archive & Standalone Studio Compatibility (`viewer`, `cosa-parser`, `kasa-energy`, `chaos`)**:
   - `examples/studio/render_report.py` and `examples/scenario/editor.py` are byte-pinned by `scripts/export_studio_zipapp.py`, `scripts/export_studio_portable.py`, and `scripts/export_scenario_preview.py`, and `examples/studio/` runs standalone without `iot_fixturekit` installed in `Local Studio report viewer` and consumer workflows.
   - **Fix**: Restored `examples/studio/render_report.py` and `examples/scenario/editor.py` to `origin/main` exact bytes; made `examples/studio/step_diagnostics_view.py` and `examples/scenario/step_diagnostics.py` self-contained (zero `iot_fixturekit.diagnostics` import required at module load time) while preserving full `step-diagnostics` + legacy report rendering via `python -m examples.studio.step_diagnostics_view`.
2. **macOS Python 3.11 FIFO Timeout**:
   - Reproduced `tests.test_file_boundaries.test_fifo_cli_rejection_without_writer_or_disclosure` on `python3.11`: passes 4/4 in 6.256s under normal load; the earlier 5s subprocess timeout was caused by concurrent external-disk I/O contention. `read_bounded_file` (`S_ISREG` + `O_NONBLOCK` + `O_NOFOLLOW`) rejects FIFOs immediately without blocking.
3. **Upstream `pip_audit` Finding in `scenario` and `probe` Workflows**:
   - `advisories.json` from run `48766634010` shows `orjson==3.13.0` (an upstream Home Assistant candidate dependency in `requirements/candidates/climate.txt`) has 4 newly published CVEs (`PYSEC-2026-4403`, `PYSEC-2026-4404`, `PYSEC-2026-4405`, `PYSEC-2026-4406`, `fix_versions: []`). Per policy, `pip_audit` was NOT disabled or relaxed.

## 2. Observed Verification Matrix

| Check | Platform / Python | Result | Notes |
| --- | --- | --- | --- |
| Full `tests/` suite (227 tests) | macOS Python 3.9.6 | PASS (227/227) | Includes `test_json_import` (10) and `test_har_replay` (5) |
| `tests.test_file_boundaries` (4 tests) | macOS Python 3.11.16 | PASS (4/4 in 6.256s) | FIFO rejection verified without writer/disclosure |
| `test_json_import` + `test_har_replay` (15 tests) | macOS Python 3.12.14 | PASS (15/15) | Includes immutability-on-fail/error checks |
| `examples/studio` (`test_zipapp_distribution`, `test_step_diagnostics_view`) | macOS Python 3.12.14 | PASS | P1/P2 exact archive parity preserved; XSS escaping verified |
| `test_json_import` + `test_har_replay` + `test_step_diagnostics_view` + `test_render_report` (34 tests) | Windows Python 3.14.3 | PASS (34/34) | Native Windows path & symlink handling verified |
| `test_json_import` + `test_har_replay` (14 tests) | Windows Python 3.11 | PASS (14/14) | Clean pass |
| Real integrations `test_real_integrations.py` (2 tests) | macOS Python 3.12.14 | PASS (2/2) | First-party Tapo + Cosa only (not independent adoption) |
| Published `docs/downloads/*.sha256` (10 archives) | macOS | PASS (10/10 OK) | `a8`, `a9`, `p1`, `p2` archives unmodified |
| Studio HTML visual preview (`PASS`/`FAIL`/`ERROR`/`NOT RUN`) | macOS | PASS | Saved to `/Volumes/OTO-APFS/fixturekit/artifacts/studio-step-diagnostics-preview.html` |
| Pilot bundle artifact + SHA-256 | macOS | PASS | `b4d1f543ffe90c1ca8a4610ed6627e81225f3f2e8e8736cdf2324e92d73e48a7` |

## 3. Exact-Head Acceptance Decision

- **Pilot Trial Ready**: YES (`examples/pilot-bundle/` and `fixturekit-pilot-bundle-preview.zip`).
- **Public Beta / Production Merge**: HOLD until hosted CI on the updated PR #23 head confirms `Tests`, `Local Studio report viewer`, `Optional comparison example`, `Loopback network chaos pilot`, and `Offline climate regression prototype` are green, and the upstream `orjson==3.13.0` CVE (`fix_versions: []`) in `scenario`/`probe` is dispositioned.
