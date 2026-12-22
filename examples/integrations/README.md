# First-Party Home Assistant Integration Examples

These examples demonstrate FixtureKit's non-destructive JSON import, HAR offline replay, and step-level diagnostics against real Home Assistant integration code:

1. **Tapo S200B/H200 (`Flyziken/tapo-s200b-h200-homeassistant`)** — exercises `custom_components.tapo_s200b_cloud.event_parser.normalize_event` directly on the existing read-only `tests/fixtures/mixed-events.json` fixture via `iot_fixturekit.json_import.run_json_import`.
2. **Cosa HA (`Flyziken/cosa-ha`)** — exercises a multi-step response, outage (`504` timeout), and recovery scenario using `tests/fixtures/cosa-endpoint.json` and `custom_components.cosa_v2.api.parse_endpoint` (plus HAR replay), verifying SHA-256 integrity of original fixtures.

> **Disclosure:** Both `cosa-ha` and `tapo-s200b-h200-homeassistant` are first-party projects owned by the FixtureKit author. These examples verify real-integration compatibility and **do not** represent independent third-party adoption.
