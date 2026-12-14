# ADR-003 — Identity and trust
Status: proposed, initial local slice implemented · 2026-12-14

Use distinct permanent identities, password verification, random opaque revocable tokens and a single active session per account. Register devices independently; require confirmation of the exact old session before switching. Persist only verifiers. A shared PIN cannot represent roles or revocation; self-contained JWTs would complicate immediate revocation, so use database-backed sessions. Guest access is ephemeral and deferred. Development login requires password each time; secure automatic reconnect and TLS bootstrap are not resolved. See security-design.md. Eight-hour session duration and global rate limit are provisional. No live migration or guest exposure.
