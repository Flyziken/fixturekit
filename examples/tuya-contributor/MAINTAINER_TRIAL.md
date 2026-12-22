# Would a local fixture-preparation helper help Tuya contributors?

A voluntary evaluation invitation, not a request to add a dependency or
change Tuya Device Handlers. FixtureKit is a separate experimental project.
The current upstream README at [72a24cb](https://github.com/home-assistant-libs/tuya-device-handlers/blob/72a24cb344e8ba2abb507f601d5fb48c72d64f51/README.md#contributing-your-quirk)
describes manual diagnostics extraction. Our optional helper prepares the
same kind of review candidate, refuses overwrites and checks the four
existing media/alarm masks before writing. Keep upstream tests and review.

## Try one synthetic example

[Download the 21.8 KB starter](https://flyzdev.github.io/fixturekit/downloads/fixturekit-tuya-contributor-a9.zip)
([SHA-256](https://flyzdev.github.io/fixturekit/downloads/fixturekit-tuya-contributor-a9.zip.sha256)).
Verify and inspect the archive, then follow its README using Python 3.12
in a disposable environment. No Home Assistant, device or upstream checkout
is needed. The positive example writes a candidate; the negative example
rejects an unmasked synthetic media field without writing a file. Repeat
the positive command to see the no-overwrite behavior. Run the five tests.

## What is already known

- Published Alpha 9, pinned wheel hash; three-platform hosted [test run](https://github.com/FlyzDev/fixturekit/actions/runs/46945051851) passed.
- The actual pinned upstream loader accepted a synthetic candidate in a first-party rehearsal.
- [30 paired timing observations](MEASUREMENTS.md): manual extraction median 20.855 ms, helper 33.644 ms, with 30/30 equal clean outputs. The helper is slower; human maintenance savings are not established.
- The helper rejects rather than silently rewrites the four media/alarm fields. Other unknown sensitive fields may remain. No privacy assurance, real-device compatibility or upstream endorsement is claimed.

## What we would like to learn

Would you keep a contributor-only helper, prefer a small project-local
script, or keep the current README instructions? Please compare one
synthetic case and report setup friction, manual steps, any false rejection,
and whether the extra checks justify the dependency. A negative answer
is useful. No new PR, installation in a production environment or real
fixture upload is requested.

Use [FixtureKit pilot issue #1](https://github.com/Flyziken/fixturekit/issues/1)
for non-sensitive feedback. Please omit real identifiers, diagnostic files,
private paths and raw logs. For suspected vulnerabilities use
[private reporting](https://github.com/FlyzDev/fixturekit/security/advisories/new).

### Decision after feedback

Proceed only if an independent reviewer finds a concrete workflow benefit
and is comfortable with the maintenance cost. If a local script solves
the same problem more simply, document that outcome and stop the adoption
proposal. No automatic upstream submission; maintainer interest and human
review are prerequisites to any contribution.
