# Security policy

## Reporting a suspected vulnerability

Do not include raw device diagnostics, credentials, personal information,
or real device identifiers in public issues, pull requests, or logs.
Use GitHub's private vulnerability reporting form:
https://github.com/FlyzDev/fixturekit/security/advisories/new
Use a minimal synthetic reproduction whenever possible.

## Repository security controls

As verified on 2026-12-02, GitHub Secret Scanning, Push Protection,
Dependabot Alerts and private vulnerability reporting are enabled.
These supplement, rather than replace, the project's local audit and
hash-locked dependency checks. Automated dependency security updates
remain disabled so proposed changes can be reviewed and exact locks
regenerated and tested deliberately.

The API returned no open secret or dependency alerts at that inspection;
initial scan completion and full dependency coverage were not established.
At checkpoint 329, the GitHub SBOM contained all 223 unique exact
PyPI name/version pairs across 14 ordinary, candidate and TP-Link
research lock files. This confirms aggregate version visibility at that
inspection, not per-manifest attribution, artifact hash verification,
native dependency coverage or completion of advisory evaluation.
Absence of alerts is not evidence that every secret or vulnerability
would be detected. Review the current [repository security dashboard](https://github.com/FlyzDev/fixturekit/security)
for live status.

Main history is protected by active repository ruleset 28600558:
branch deletion and non-fast-forward updates are prohibited, with no
configured bypass actors. Normal fast-forward updates remain allowed
by policy; pull requests and required status checks are not enforced
by this ruleset. Default Actions workflow permissions are read-only,
and Actions cannot approve pull requests. These settings are
defense-in-depth, not independent review or release attestation.

Version tags matching v* are protected by active ruleset 28600832:
updates and deletion are prohibited, with no configured bypass actors.
New tag creation remains permitted. GitHub immutable releases were
enabled at checkpoint 333 for future publications. Prepare a draft,
attach and verify all assets, then publish. Existing Alpha 1–9 release
assets are not retroactively immutable; retain exact published hashes
and never replace those artifacts. Alpha 9 asset digest metadata
matches the recorded release at this inspection.

## Security boundaries

FixtureKit performs local projection and heuristic fixture checks.

Do not run untrusted code on a personal self-hosted runner.

See [THREAT_MODEL.md](THREAT_MODEL.md) for the current first-party trust
boundary and resource-limit review, including residual risks.
