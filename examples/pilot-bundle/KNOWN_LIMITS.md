# Known Limits (Beta Pilot)

1. **Read-only local files only**: JSON directory import and HAR replay never modify original files and never make live network requests.
2. **Bounded inputs**: Individual JSON/HAR files are capped at 8 MiB (`MAX_JSON_BYTES`), manifests at 64 steps (`MAX_STEPS`), and virtual time at 600,000 ms (`MAX_ELAPSED_MS`).
3. **Symlinks & traversal rejected**: Symlinked fixture roots, intermediate symlink directories, symlinked fixture files, absolute paths, and `..` traversal are rejected by design.
4. **Heuristic privacy auditing**: `audit_json` and HAR header/cookie checks catch common patterns (tokens, passwords, JWTs, private keys, URI credentials, emails, MACs, `Authorization`/`Cookie` headers), but are **not** a guarantee of complete secret detection. Always review fixtures before sharing.
5. **HAR scope**: Supports JSON and plain-text response bodies, `sequential`/`first`/`by-index` selection, and `startedDateTime` virtual timing. Binary/encoded bodies and general-purpose HTTP proxying are out of scope.
6. **First-party examples**: Bundled `cosa-ha` and `tapo-s200b-h200-homeassistant` examples are first-party owned integrations, not independent third-party adoption.
