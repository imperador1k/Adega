# ADEGA — Relational database design
Version 0.1 · 2026-12-14 · Design baseline, not deployed

Extends the 2026-12-13 domain model and use case specification. SQLite stores durable identity and social records; live mouse input is not persisted. The migration is intended for a fresh development database only. It deliberately does not provision real accounts or touch the working shared-PIN prototype.

## Schema

| Table | Responsibility |
|---|---|
| accounts | Permanent Owner/Admin identities; password hash only |
| devices | Registered device and credential verifier |
| sessions | Revocable authentication; permanent account/device XOR guest grant |
| gatherings | One open event; Party Mode flag |
| access_requests | Visitor request, one-time handle verifier, approval/redemption state |
| guest_access | Temporary identity scoped to a gathering and originating request |
| guest_permissions | Explicit allowlist of delegated permissions |
| control_leases | Exclusive controller; increasing generation |
| control_requests | Pending guest delegation requests (persistence detail added for UC-10) |
| entertainment_applications | Application catalogue |
| application_actions | Allowlisted actions; guest-safe flag defaults to false |
| music_requests | Local suggestion queue; no automatic Spotify playback assumed |
| votes | One vote per permanent account or guest grant, not per session |
| audit_events | Selected security and administrative events |

Use opaque text IDs, integer Unix UTC seconds for durable timestamps, and monotonic timers for live input watchdogs. A gathering is open when ended_at is NULL; a lease is held when ended_at is NULL. Derive these states instead of maintaining two sources of truth. Access request expires_at represents the current stage deadline; approval may renew the redemption window. Guest expiration and permanent refresh policies remain open. Session expiration must be checked at runtime even when status is ACTIVE. Hashes/verifiers are placeholders in tests only; secure issuance and password hashing belong to the authentication design. SQL constraints limit the Owner count to at most one; initial provisioning must create exactly one Owner and one Admin. Owner recovery remains undecided.

## Database enforcement vs service policy

Partial unique indexes enforce one active permanent session per account, one active guest session per grant, one open gathering, one held lease and one vote per participant per request. A composite foreign key ensures a device belongs to the account in its session. CHECK constraints forbid mixed permanent/guest identities and unsupported guest permissions. Foreign key enforcement must be enabled on each connection. The schema is not the authorisation boundary: role priority, expiry, revoked parent records, one-time redemption, allowed state transitions, gathering membership of voters, audit hygiene, safe application execution and all multi-row lifecycle updates are enforced by the application services. In particular a revoked session may still have a held lease if a service fails to perform the required transaction; dispatch must reject it and recovery must clear it. No arbitrary SQL is exposed to clients.

## Transaction boundaries

Use one backend control executor/lock to serialise control transfer and input dispatch, with BEGIN IMMEDIATE for state changes (short transactions; no network or external commands during a DB transaction). Check all authorisation and current state after acquiring the lock. Commit the new database state before acknowledging it; release old held input, discard queued stale commands and fail closed if cleanup fails. Never acknowledge a new controller until input cleanup succeeds. Reconcile state on process startup; monotonic live timers do not survive restart. Database generation increases with new leases; include a server boot identifier in live protocol if needed after database restoration.

- Device switch: authenticate and confirm; end old lease, revoke old session, insert new session, audit atomically. No implicit control grant.
- Lease acquisition/takeover: verify role and delegation, expire stale lease, end old lease, insert new lease, audit. Command dispatch rechecks session, permission, generation and deadline at execution under the same executor. Already dispatched external effects cannot be undone.
- Guest approval/redemption: verify active gathering, pending request or approved unredeemed handle and deadline; approve grant or redeem once and issue session transactionally. Never log handles.
- End gathering: end guest leases, invalidate pending control/access requests, revoke guest grants and sessions, cancel pending music requests, disable Party Mode, close gathering and audit in one transaction. Permanent sessions stay active.
- Vote: validate active gathering, Party Mode, permission, participant identity and target membership; insert unique vote. No control lease required.

## Operations and privacy

Enable foreign_keys on every connection; choose busy_timeout and WAL mode during implementation and verify filesystem suitability. Run migrations once in version order, using user_version; back up using SQLite backup API (not a naive copy of an active WAL database). Production DB and secrets stay outside Git with restricted permissions. Proposed audit retention: 30 days, subject to confirmation. Define retention/deletion policy for guest names and social history before guest deployment. No credentials, raw keyboard text or mouse movements in audit records. No direct network connection to SQLite.

## Validation

Run from repository root: `python -m unittest discover -s backend/tests -p test_schema.py -v` (Windows may use `py -3`). The 14 schema tests ran successfully against in-memory SQLite on 2026-12-14 in the development sandbox. They test structural constraints, not concurrent transactions, authentication, Android, transport or OS integration. The migration has not run on the Acer. Guest features are modelled now but not enabled in the MVP. Next: sequence diagrams and API/security design; HTTPS and trusted discovery remain unresolved.

References: https://www.sqlite.org/partialindex.html ; https://www.sqlite.org/foreignkeys.html ; https://www.sqlite.org/lang_transaction.html
