# FixtureKit — checkpoint 365 product and operational status

Assessment on 2026-12-02. Evidence is revision-specific; this is a first-party
assessment, not independent acceptance or a security certification.
Published Core remains experimental 0.1.0a10. Beta HOLD.

## What is usable now

| Workflow | Entry point | Scope |
| --- | --- | --- |
| Core projection and audit | [PyPI Alpha 10](https://pypi.org/project/iot-fixturekit/0.1.0a10/) / [Quickstart](QUICKSTART.md) | Python 3.9+, local, no mandatory dependencies |
| Mixed fixture CI | [Starter ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-mixed-starter-a9.zip) | Four synthetic groups, published A9 |
| Response replay | [Starter ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-response-replay-a9.zip) | Synthetic offline test boundary |
| Tuya contributors | [Guide](https://flyzdev.github.io/fixturekit/tuya-contributor/) | Optional contributor helper, preserves four upstream mask requirements |
| Studio reports | [Recorded demo](https://flyzdev.github.io/fixturekit/studio-demo/) | Historical first-party CI observations, not live results |
| Offline Studio desktop | [P2 guide](examples/studio/DESKTOP_PORTABLE.md) | Python ZipApp, optional Tk, local verified reports and history |

Alpha 10 public distribution bytes and clean installation verified; 213 source tests, 21 installed integration tests, 10 hook cases, five platform jobs and full 2/2 hook advisory coverage passed. Historical Alpha 9 Studio evidence follows. Supported Studio matrix: 96/96
observations and 13/13 collection files, hosted run 46934932079.
Extended Linux/macOS: 94/94 plus 24/24 separate climate observations,
run 46932673122. Cosa and Tapo first-party regression/replay consumers
and the Plugwise pilot are evidence of technical utility, not adoption.
Tuya starter: exact public download and hosted 3/3 platform acceptance
(run 46945051851). Native Windows EXE remains an unsigned local review
candidate only. Eight public portable archives include historical
Alpha 8 downloads; they are not eight independently supported products.

An additional existing first-party report-contract consumer was
upgraded from Alpha 5 to Alpha 9 in CP343–345. The two existing
FixtureKit report tests passed unchanged in isolation; all nine
consumer tests passed with a hash-verified Alpha 9 wheel, and hosted
CI passed at the exact dependency-only commit. This is an existing
development-only dependency migration, not independent adoption.
No live service, production data or published FixtureKit bytes changed.

## Scenario Preview P2

P2 corrects the editor closing with applied but unsaved steps. The [historical P1 archive](https://flyzdev.github.io/fixturekit/downloads/fixturekit-scenario-preview-p1.zip) remains byte-identical for pinned consumers; save before closing P1.

A separate experimental [source bundle](https://flyzdev.github.io/fixturekit/downloads/fixturekit-scenario-preview-p2.zip) combines custom climate and switch manifests, deterministic virtual time and a structured Tk editor. The published Core stays at Alpha 10. Source archive identity was reproduced on macOS, Linux and Windows; native macOS and Windows Tk programmatic acceptance passed. Linux GUI, human usability/accessibility and independent review remain open. See [setup and limitations](examples/scenario/PORTABLE.md). This is not an installed Core command or a self-contained executable.

## Current CI starter onboarding

CP348 corrected both copyable CI workflow templates to the published
Alpha 9 wheel and exact SHA-256. Local targeted regressions passed 40/40;
a clean environment installed the pinned public wheel and completed both
single-profile and mixed-profile audits. Historical Alpha 8 and current
Alpha 9 starter ZIP bytes remain unchanged. The five-platform Core Tests
run [46968457764](https://github.com/FlyzDev/fixturekit/actions/runs/46968457764)
passed at the correction revision `0178e33`; replay, Tuya contributor and
Pages workflows also passed. This is first-party evidence, not an external
review. No Core runtime or published package changes were needed.

## Decision and priority order

| Priority | Work | Completion condition |
| --- | --- | --- |
| P0 | Independent workflow evaluation | Concrete feedback on an existing maintainer test, positive or negative |
| P0 | Independent security review | Review exact published release and documented boundaries; triage actual findings |
| P1 | Product onboarding | Fix reproducible setup or usability friction identified by a user or a fresh task-specific review |
| P1 | Reduce operational overhead | Measure CI activity and remove redundant work only where coverage remains intact |
| P2 | Distribution reproducibility | A9 canonical fresh-build rehearsal passed 3/3 (46949770167), 6/6 output files verified; raw Windows bytes still differ. Reassess generalization only for a real future candidate |
| P2 | Studio accessibility and stable HA scope | Actual assistive-technology review remains open; scoped stable TP-Link lifecycle accepted 2/2 (46953164577), separate from Studio |
| Deferred | Native Windows release | Clean host, native advisory coverage, redistribution clearance and signing |
| Deferred | More engines and profiles | Resume only for a demonstrated integration need |

Do not expand Tuya-specific features absent a concrete need. Do not
repeat accepted tests merely to accumulate checkpoints. Security fixes
take precedence over the feature freeze when supported by evidence.
Do not publish beta or change historical artifacts to claim progress.

## Repository and publication protection

CP325–335 enabled Secret Scanning, Push Protection, Dependabot Alerts
and future immutable GitHub releases, with private vulnerability
reporting already enabled. Main history and version tags have active
rulesets 28600558 and 28600832. Normal fast-forward push was verified.
The GitHub SBOM matched 223/223 exact PyPI pairs from 14 selected locks;
this is aggregate visibility, not comprehensive native coverage or
proof that advisory evaluation is complete. Alpha 10 is immutable; earlier release assets
are preserved by policy and are not retroactively immutable. See
[Security policy](SECURITY.md) and [future publication procedure](RELEASE_DECISION.md).
Automatic dependency updates remain disabled; hash locks are reviewed
deliberately. No independent security certification is claimed.

## Adoption and operational handoff

The first alpha release was published 2026-12-01; Alpha 9 was published
2026-12-02, followed by Alpha 10 the same UTC day. The observation window is too short to judge organic demand.
At this checkpoint, both public evaluation issues have zero comments;
no independent adoption is established. Owner-visible traffic baseline
is kept locally, not in the public repository. Clone counts may include
our own automation and CI.

Use the existing [pilot](PILOT.md), [Tuya maintainer trial](examples/tuya-contributor/MAINTAINER_TRIAL.md),
[workflow feedback issue](https://github.com/Flyziken/fixturekit/issues/1)
and [technical review issue](https://github.com/Flyziken/fixturekit/issues/2).
No unsolicited upstream PR, issue or comment. No engagement inflation.
If independent feedback does not arrive, do not turn that into a new
feature backlog. Preserve the accepted artifacts and work only on
demonstrated defects, material friction or an authorized review path.

Checkpoint 301: [CI operations](CI_OPERATIONS.md) records a measured
100-run sample and narrow push-only documentation exclusions in six
optional workflows. Main matrix, PR tests and publication gates remain
unchanged; CP316 observed comparison/replay filtering on two documentation-only
pushes, with successful Core Tests and positive trigger controls.
Freeze CI changes absent measured friction.
See [current beta gates](BETA_WORKLIST.md) and [roadmap](ROADMAP.md).

CP339–340: a synthetic vacuum ENUM mismatch inspired by Tuya issue
838 was retained by the published helper and accepted by the pinned
upstream loader. Manual extraction gave byte-identical output. Actual
device diagnostics and complete observed values are required upstream;
no contribution was submitted. See [maintainer evaluations](examples/pilot/MAINTAINER_EVALUATIONS.md).
Do not repeat this equivalence experiment or claim an adoption benefit.

CP342: main 6368750, Core Tests 46961176213 successful, both evaluation
issues still zero comments. Independent evaluation, security review
and interactive accessibility remain external gates. No new candidate
or feature scope justified. Resume on an actual finding, a documented
user workflow problem, or a reviewer willing to evaluate the existing
pilot. A real review may recommend keeping the simpler local approach.
