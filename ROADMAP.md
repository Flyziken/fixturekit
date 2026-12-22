# FixtureKit roadmap

Our goal is a reliable, local-first test fixture toolkit for IoT and Home
Assistant integration developers. Progress is evidence-driven, not tied to
arbitrary release dates. FixtureKit is experimental; it is not a comprehensive
secret scanner, an anonymizer, or a privacy guarantee.

## 1. Published alpha and consumer baseline

- [x] Verify source, installed-package and hosted release tests.
- [x] Publish the verified Alpha 6 GitHub prerelease and artifact checksums.
- [x] Complete the PyPI publication workflow.
- [x] Verify public PyPI artifacts, clean installation and current documentation.
- [x] Publish Alpha 7 resource-hardening changes and verify exact published
      bytes and fresh installation.
- [x] Upgrade existing public first-party consumer tests (Cosa and Tapo) to Alpha 7;
      local and hosted tests passed.
- [x] Evaluate another meaningful offline configuration-testing workflow.
      Recorded synthetic switch consumer replay passed against published
      Alpha 8 on Linux, macOS and Windows; independent feedback pending.

**Exit criteria:** reproducible installation and passing consumer tests.
No production device or cloud access is needed.

## 2. Security and reliability

- [x] Document threat model, trust boundaries and known detection limitations
      ([first-party review](THREAT_MODEL.md)); independent review remains open.
- [x] Evaluate structured HAR header and cookie auditing using synthetic inputs.
      Scoped implementation published in Alpha 10; the pinned one-file HAR CI
      example passed hosted clean/finding/invalid acceptance ([PR #8](https://github.com/FlyzDev/fixturekit/pull/8)).
      This is not complete HAR sanitization or independent security review.
- [x] Add seeded generative tests for strict projection, determinism and
      nonmutation of input (256 valid and 128 invalid synthetic cases).
- [ ] Expand malformed, oversized and deeply nested input regression tests.
- [ ] Verify safe failure behavior across CLI, library, pytest and pre-commit.
      Cross-entry-point oversized-input rejection and audit error precedence
      passed; actual hook consumer checks passed. Broader mitigation review remains open.
- [ ] Review distribution integrity, CI permissions and build reproducibility.
      [Local archive and hook review](DISTRIBUTION_REVIEW.md) passed; same-environment wheel and normalized source archive repeatability
      passed; hosted normalized candidate passed. Internal wheel/source integrity
      checks strengthened. Independent
      and cross-platform build reproducibility remain open.
- [x] Measure time, CPU and peak RSS on fixed representative synthetic fixtures
      ([measurements](RESOURCE_MEASUREMENTS.md)); worst-case bounds not established.

**Exit criteria:** known high-severity reproducible findings addressed or
documented with mitigations; resource measurements and supported CI checks pass.

## 3. Hardware-independent IoT testing toolkit

The proposed modules extend the existing Core and Audit, rather than
replacing integration-specific protocol libraries or test frameworks.

- [ ] **Diff:** deterministic JSON structural and type drift reports for two
      reviewed snapshots; optional local paths, no raw values in reports.
- [ ] **Replay:** offline response/event sequences injected through existing
      consumer test boundaries. Evaluate VCR.py and existing mocks before
      designing protocol adapters; no live network or credential replay.
- [ ] **Scenarios:** deterministic timeouts, disconnects, stale data, malformed
      responses and reorder/duplicate events; virtual time where appropriate.
- [ ] **Collect:** explicit user-initiated local import of supported captures.
      No passive monitoring, automatic uploads or device control.
- [ ] **Registry:** small versioned synthetic fixture corpus with provenance
      and compatibility metadata; no real private diagnostics.
- [ ] **Studio:** consider a local visual editor only after the CLI workflows
      prove useful. No GUI or universal simulator promised.

**Exit criteria:** Diff and Replay prototypes demonstrate real consumer test
value beyond existing tools. Compare behavior, maintenance cost and safety;
defer modules without evidence of need.

## 4. Real integration workflows

- [x] Improve Cosa thermostat fixture coverage for missing optional humidity
      and invalid values against the pinned real parser ([PR #6](https://github.com/FlyzDev/fixturekit/pull/6)).
- [ ] Evaluate stale Cosa values if a concrete consumer need is identified.
- [x] Improve Tapo event tests for order, deduplication and optional parameters,
      including neutral rotations at shared timestamps in the actual first-party
      consumer ([consumer PR #3](https://github.com/FlyzDev/tapo-s200b-h200-homeassistant/pull/3)).
- [x] Evaluate an additional offline report contract in a first-party consumer;
      synthetic inventory freshness and offline attribution cases passed.
      No private consumer data or independent acceptance is claimed.
- [ ] Document reproducible examples and limitations for each useful workflow.

**Exit criteria:** meaningful test improvements in actual consumer projects.
First-party use is not independent adoption. No dependencies added solely
to increase usage metrics.

## 5. Beta readiness

- [ ] Validate newcomer setup using the public documentation and released wheels.
      First-party released-wheel quickstart passed; independent newcomer feedback pending.
      See [beta readiness](BETA_READINESS.md) for evidence and open gates.
- [x] Document current alpha schema compatibility, error codes and migration
      discipline ([contract](COMPATIBILITY.md)); no stable guarantee yet.
- [ ] Test published examples across supported CI environments.
      The published-package no-checkout quickstart passed on Linux, macOS
      and Windows ([run 46851787621](https://github.com/FlyzDev/fixturekit/actions/runs/46851787621));
      full Studio portability is assessed separately. The portable switch
      replay ZIP passed five hosted byte checks and a live-download
      rehearsal; see the evaluation guide.
- [ ] Improve actionable errors without disclosing input contents.
      Studio now distinguishes existing output directories and points to
      retained reports; its [recovery guide](examples/studio/README.md#recover-from-an-incomplete-studio-run)
      explains fixed reason codes. Broader error-path review remains open.
- [ ] Invite independent technical and security review.
      [Evaluation guide](REVIEW_GUIDE.md) and public review issues are available;
      genuine external review is still pending.

**Exit criteria:** stages 1–4 complete, repeatable setup, clear limitations,
no known unresolved critical/high-severity findings and a defined independent
review path. Beta remains prerelease software.

## 6. Stable 1.0 and adoption

- [ ] Collect genuine independent pilot feedback.
- [ ] Aim for three independent pilots, two independent repository evaluations
      and one sustained external integration.
- [ ] Complete independent security review and disposition of findings.
- [ ] Confirm stable public contracts and compatibility before 1.0.

These are goals, not achieved adoption metrics. No stable release is promised
until the acceptance criteria are satisfied.

## Contribute

Try the [quickstart](QUICKSTART.md) with synthetic inputs, report workflow
feedback in [pilot issue #1](https://github.com/Flyziken/fixturekit/issues/1),
or participate in [independent review #2](https://github.com/Flyziken/fixturekit/issues/2).
For suspected vulnerabilities, follow [SECURITY.md](SECURITY.md). Never post
real credentials, raw diagnostics or personal identifiers.

## Upstream reuse experiments

Prefer established open-source engines and small documented adapters over
reimplementing mature tools. Keep the core dependency-free and optional
laboratory dependencies separate.

- [x] Local synthetic projection and offline replay using VCR.py and aiohttp
      ([example](examples/replay/README.md)); hosted verification passed.
- [x] Validate through the real Cosa API client: ten synthetic success/error
      replay cases passed locally and consumer hosted CI passed.
      [Cosa replay tests](https://github.com/FlyzDev/cosa-ha/tree/main/replay_tests).
- [x] Extend replay to a second consumer and define a reusable adapter contract.
      Cosa and Tapo use the same reviewed test-only helper; hosted acceptance
      passed. Portable Alpha 9 response replay starter verified from public URL.
      Independent adoption and full transport coverage remain open.
- [ ] Evaluate HAR Capture on synthetic HAR inputs before adding an adapter.
- [x] Evaluate DeepDiff on synthetic fixtures: 11 local tests passed
      ([example](examples/diff/README.md)); hosted verification passed.
- [x] Bounded comparison adapter, reused by both climate scenarios; hosted checks passed.
- [x] Actual Cosa parser comparison: 12 local mutation cases distinguish
      diff, parser and fixture policy outcomes ([example](examples/diff/cosa/README.md)).
- [x] Hosted consumer comparison passed.
- [x] Fixed Cosa compatibility report: observed diff counts, parser and
      projection outcomes, reviewed expectation matching and CLI exit status.
- [x] Hosted Cosa JSON report verified.
- [x] Bounded offline compatibility viewer and mixed Lab dashboard.
- [x] Hosted HTML compatibility artifact verified byte-for-byte.
- [x] Second consumer: python-kasa energy representation pilot, 12 local
      cases passed ([example](examples/diff/kasa/README.md)).
- [x] Hosted second-consumer tests passed.
- [x] Multi-consumer compatibility reporting and offline Studio viewer,
      separating normalization outcomes from policy decisions.
- [x] Hosted Kasa and Cosa JSON/HTML artifacts verified.
- [x] Fixed-scope unified report collection with canonical order, hashes and
      aggregate status; local four-report collection verified.
- [x] Hosted consumer collection and climate artifacts verified.
- [x] Fixed single-entry execution runner across separate dependency environments.
- [x] Local prerequisite check, progress on stderr and fixed failure diagnostics.
- [x] Fresh full runner on GitHub CI passed; all four reports and hashes verified.
- [x] Dashboard navigation cards, failure prioritization, expected-outcome
      details and responsive/print stylesheet; structural regressions passed.
- [x] Recorded public Studio demo verified over HTTP; dependency-free local
      demo collection from a source checkout; offline viewer matrix passed
      on Linux, Windows and macOS.
- [x] First-party browser visual, keyboard and print review completed.
- [ ] Independent assistive-technology and beta acceptance review.
- [x] Evaluate HASS Test Data Creator v1.2.1: 46 selected upstream tests
      and two FixtureKit bridge tests passed locally in a disposable HA fixture
      ([example](examples/ha-lab/README.md)); hosted verification passed.
- [x] First shared climate-recovery scenario contract: five validation tests
      and one combined HA/FixtureKit/VCR.py/DeepDiff test passed locally
      ([example](examples/scenario/README.md)); hosted verification passed.
- [x] One-command synthetic lab runner with version checks, temporary
      upstream checkout, bounded JUnit report handling and JSON results.
- [x] Hosted one-command runner passed.
- [x] Local Studio HTML report viewer, 11 local tests and actual Lab
      report rendering verified ([example](examples/studio/README.md)).
- [x] Hosted Studio viewer passed.
- [x] Second bundled scenario: frozen sensor and recovery, selectable runner
      and backward-compatible Studio reports; both local workflows passed.
- [x] Both hosted scenarios passed.
- [x] Multi-report Studio dashboard, aggregate counts, per-run navigation
      and desktop/mobile headless Chrome smoke checks passed.
- [x] Fixed scenario catalog and unified Studio execution/report command,
      both scenarios and generated dashboard verified locally.
- [x] Hosted unified Studio execution passed.
- [x] Toxiproxy v2.13.0 loopback pilot: latency, timeout, disconnect and
      recovery tests passed repeatedly on macOS ARM64.
- [x] Hosted loopback network chaos pilot passed ([run 46848078932](https://github.com/FlyzDev/fixturekit/actions/runs/46848078932)).
- [x] Optional Studio network report producer and offline viewer: all three real loopback checks passed on macOS with pinned Toxiproxy and Python 3.12; schema and failure regressions passed.
- [x] Hosted standalone Studio network report workflow passed (run 46864986044).
- [x] Explicit network scope in unified runner and collector passed on macOS (3/3; manifest hashes verified).
- [x] Hosted unified network scope passed (run 46867175185).
- [x] Pinned python-kasa 0.13.0 IoT protocol/TCP transport: latency, timeout, disconnect and fresh-value recovery passed locally against a synthetic loopback peer.
- [x] Kasa automatic retry recovery and exhaustion verified locally with real request counts; separate five-case Studio scope implemented.
- [x] Hosted Kasa transport report passed (run 46867175185).
- [ ] Actual bundled application integration acceptance.
- [x] Home Assistant DataUpdateCoordinator/CoordinatorEntity loopback timeout and disconnect recovery: 2/2 first-party macOS passes with a synthetic Kasa update adapter.
- [x] Local Home Assistant scheduled polling, state publication and entity unload: real EntityPlatform and state_changed events across a loopback timeout; no peer requests after removal.
- [x] Explicit ha-network Studio scope: three real coordinator cases passed locally; JSON, offline dashboard and manifest hashes verified.
- [x] Opt-in extended Studio catalog: all seven report identities passed locally (47/47 checks), with eight collection file hashes verified.
- [x] Separate recorded extended demo prepared from the local 47-check run; byte reproduction and desktop/mobile browser checks passed.
- [x] Live extended demo deployment: all ten hosted files matched the checkout bytes.
- [x] Hosted extended catalog passed (run 46867175185); all seven reports and eight collection file hashes independently recomputed locally.
- [x] Offline collection integrity verifier; tampering, missing files and failed-test status separation checked.
- [ ] Actual bundled integration lifecycle acceptance.
- [x] Sampled first-party Studio visual review (screen and print); independent accessibility acceptance remains open.
- [ ] Compare standalone simulator and generalize only proven scenario types.
- [ ] Compare external HTTP mock engines and network-fault tools; choose
      only what improves a demonstrated workflow.

Review exact licenses, notices, supported versions and security boundaries
before bundling or redistribution. This list is a plan, not a claim that
these projects are already integrated or endorse FixtureKit.

## Supply-chain follow-up

- [x] Pin direct GitHub Actions references and enforce repository permission
      and publication policy checks.
- [x] Upgrade HA-network and Cosa to Home Assistant 2026.11.3 / Python 3.14; local compatibility tests and two point-in-time advisory scans passed.
- [x] Scan climate, replay, Kasa-only and tooling Python inventories; identify climate and uv findings; update CI uv pin.
- [x] Verify hosted HA-network/Cosa upgrade; upgrade shared climate harness and reduce advisory findings to one dependency (Pillow).
- [x] Standalone HA lab shared requirements upgrade (48 local tests); scan and rebuild Go proxy with 1.27.4, no known binary findings.
- [x] Hosted climate/lab/proxy upgrades verified.
- [x] Resolve the historical Pillow constraint for the tested official
      HA 2026.11.3 harness (Pillow 13.0.0; checkpoint 165).
- [x] Three hash-locked wheel-only Python environments, local clean scans and test acceptance; automated six-job audit matrix configured.
- [x] Hosted six-job lock matrix passed; unified Kasa Energy and Kasa Network hash-locked execution implemented.
- [x] Verified habluetooth source and hash-locked build tooling; local candidate wheel generated.
- [x] Inventory both HA source-only dependencies and build local candidates.
- [ ] Establish full build provenance, lock remaining Studio scopes and review independent security feedback.

- [x] Inventory 124 HA candidate package/version pairs; build both
      source-only dependencies and validate both scratch locked installs.
- [x] PyRIC fixed-timestamp same-host wheel repeatability.
- [x] Validate final wheel bytes in scratch runtime environments.
- [ ] Establish cross-host native build provenance.

- [x] Validate final timestamp-normalized PyRIC wheel in both local
      hash-checked HA candidate environments; configure Linux/macOS
      candidate build/audit/test workflow without binary uploads.
- [x] Hosted Linux/macOS candidate workflow passed.
- [ ] Decide default runtime lock promotion after remaining provenance review.

- [x] Record candidate toolchain version/ABI/SDK and fixed input/output
      digests in unsigned evidence; inspect source license notices.
- [ ] Verify completed hosted candidate results and evidence, evaluate
      native Windows Cosa and decide default runtime promotion.

- [x] Confirm first hosted HA candidate Linux/macOS matrix and
      recheck downloaded audit/compatibility evidence.
- [x] Implement explicit experimental Studio HA candidate mode,
      without changing default execution.
- [x] Hosted opt-in Studio execution and toolchain evidence passed.
- [ ] Obtain independent acceptance; the historical Pillow gate is
      closed for the tested official harness.

- [x] Hash-lock the one-package HTTP Network scope and add Linux/macOS
      advisory jobs; real local report and integrity checks passed.
- [x] Hosted opt-in and HTTP lock audit evidence passed.
- [ ] Complete independent acceptance and remaining release gates before beta.
- [x] Hosted read-only verification of the exact published Alpha 8 artifacts
      (46909703960) and installed nested pre-commit environment advisory
      coverage (46910336130); temporary build-isolation coverage remains open.

## Current priorities

Checkpoint 300: [product and operational status](PROJECT_STATUS.md) is
the current priority ordering. Freeze speculative feature growth;
prioritize independent evaluation, demonstrated defects and measured
operational overhead. Published artifacts remain immutable.

Checkpoint 297: the Tuya contributor starter has passed public and
three-platform functional acceptance. The [focused maintainer trial](examples/tuya-contributor/MAINTAINER_TRIAL.md)
is ready for voluntary evaluation. Freeze further Tuya-specific feature
expansion until a genuine external need is identified; accept a local
script as a valid competing solution. Do not count first-party work as
independent adoption.

Checkpoint 290: freeze native Windows prototyping at the local unsigned
review candidate. Public P2 remains available. Prioritize a maintainer
using one existing test, actionable independent feedback, and reducing
integration friction. The short [maintainer pilot](PILOT.md) is the
entry point; no unsolicited upstream issue, PR or comment. Stars,
downloads and first-party experiments are not adoption.

Checkpoint 250 assessment (2026-12-02): published Alpha 9 Core,
exact public artifact verification, supported Studio matrix, extended
Linux/macOS catalog and the public mixed-profile starter are accepted
within their tested scopes. Cosa and Tapo first-party regression and
replay work and the Plugwise helper example demonstrate practical
consumer workflows. They do not demonstrate external adoption.

Next engineering priorities are release/distribution reproducibility and
real accessibility review. The second-consumer replay contract was accepted
within its synthetic test scope at checkpoint 256.
CP314 accepted the separate stable HA 2026.12.0 scoped TP-Link
research on Linux/macOS. Keep its one-test/seven-observation evidence
separate from Studio totals; promote only for a demonstrated need. The structured HAR
experiment was blocked at checkpoint 216 and remains unvalidated;
do not treat it as a completed mitigation. Avoid adding engines or
rerunning successful suites without a demonstrated reason.

Independent review and newcomer feedback remain required. Issues #1
and #2 now target Alpha 9 and the public starter, not a superseded
release. Do not infer independent acceptance from first-party tests or
issue publication. Beta HOLD; no numerical completion percentage
or release date is established.

See [Beta acceptance worklist](BETA_WORKLIST.md) for the current checkpoint's
consolidated priorities, exact evidence and remaining release blockers.
