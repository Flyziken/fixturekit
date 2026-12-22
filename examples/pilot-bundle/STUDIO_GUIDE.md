# Studio Diagnostics Guide

FixtureKit Studio renders self-contained, offline HTML reports (`default-src 'none'`, no JavaScript, no external requests).

## Generating a Studio Report

```bash
python -m examples.studio.step_diagnostics_view json-report.json har-report.json > studio-report.html
```

## Reading Step-Level Diagnostics

Each step row displays:
- **Step**: 1-based step number (with direct anchor `#run-<N>-step-<M>`).
- **Virtual time**: Elapsed virtual milliseconds (`0 ms`, `5000 ms`, or `—` when `NOT RUN`).
- **Status**: `PASS`, `FAIL` (expectation or transition mismatch), `ERROR` (missing/malformed input, security finding, timeout, or reader failure), or `NOT RUN` (skipped after an earlier error).
- **Failure category**: Fixed safe category such as `expectation mismatch`, `state transition mismatch`, `response validation error`, `missing response`, `timeout`, or `security audit finding`.
- **Response validation**: Whether the fixture/HAR response was readable, valid, and passed privacy auditing.
- **Expectation**: Whether observed output matched `expected`.
- **State transition**: Whether `expect_transition` (`changed` / `unchanged`) matched between consecutive steps, or `N/A`.
- **Safe diff summary**: Structural diff counts (e.g., `values changed: 1`) without exposing raw payload values, tokens, or stack traces.

When any step fails or errors, the **Needs attention** panel at the top provides a **Jump to Step N** link directly to the first failing step.
