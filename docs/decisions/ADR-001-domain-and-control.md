# ADR-001 — Separate authentication, gathering and control

Status: proposed design, grounded in agreed requirements · 2026-12-13

## Context
ADEGA has two permanent identities, temporary visitors, and a single entertainment screen. Multiple people may participate socially without simultaneous remote commands. The existing shared-PIN proof of concept does not enforce these rules.

## Decision
Model Account, Device, Session, Gathering, GuestAccess and ControlLease separately. Use one modular backend, SQLite for durable state, and a serialized control executor for external effects. Model Party Mode as a gathering feature. Only one authenticated permanent session per account and one active control lease across the system. Permissions and lease checks remain server-side.

## Alternatives
- One shared PIN: simple but no identity, individual permissions or revocation; rejected for new system.
- A single login/control state: conflates social participation with control; rejected.
- Multiple services and distributed locks: unnecessary for one Acer and complicate resource use and deployment; deferred.

## Consequences
Explicit lifecycle rules and transaction boundaries are required. Stale input must be rejected at dispatch; already executed effects cannot be reversed. Revoke guest access when ending a gathering. Preserve current proof of concept during isolated development, but retire legacy shared-PIN path before guest deployment. Strict OS-level separation for Admin power restrictions and secure transport remain unresolved. Third-party remotes and physical input remain outside ADEGA arbitration.

## Open policy choices
Timeouts, permanent credential renewal, restart behaviour, audit retention, guest-safe app adapters and trust bootstrap remain proposals to validate. No code or migrations delivered in this ADR.
