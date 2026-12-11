# Preparing Anonymized Fixture Samples Safely

Before sharing any fixture sample for debugging or pilot feedback:

1. **Replace credentials and identifiers** with safe placeholders:
   - Tokens, passwords, API keys, cookies, `Authorization` headers: `<redacted>`, `**REDACTED**`, or `__REDACTED__`
   - Emails: `user@example.invalid`
   - Hostnames/URLs: `device.example.invalid`
   - MAC addresses: replace real hardware MACs with synthetic placeholder values or `<redacted>`
2. **Audit locally with FixtureKit before sharing**:
   ```bash
   iot-fixture-audit path/to/your-fixture.json
   iot-fixture-audit path/to/your-capture.har
   ```
   A clean file prints `"findings": []` and exits `0`. If findings appear (exit `1`), inspect and redact locally.
3. **Verify your original files were untouched** (optional):
   `iot-fixturekit` opens fixtures read-only; you can compare `sha256sum` / `shasum -a 256` before and after running.
