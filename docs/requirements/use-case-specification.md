# ADEGA | Use case specification

**Version:** 0.1 (design draft)  
**Date:** 2026-12-13  
**Scope:** Private entertainment system, Android app, local guest web interface, launcher and backend.

## Boundary and release plan

The existing GTK launcher and shared-PIN web remote are a working proof of concept, not the new permission system. Preserve them during isolated development. Before admitting guests, retire the legacy shared-PIN command path and secure communication. The public website, remote Internet access, Wake-on-LAN and home automation are outside the initial release. Kotlin/Compose, Python, SQLite and a modular monolith remain the planned architecture.

## Actors

- **Owner:** one protected permanent account, inherits Administrator use cases and gains owner-only functions.
- **Administrator:** permanent account, manages entertainment and guests; no dedicated power or infrastructure administration.
- **Visitor:** unauthenticated person who can request access, not an approved guest.
- **Guest:** temporary approved access tied to a gathering. Guest is not a subtype of Administrator.

Physical controls and third-party remotes are outside ADEGA's exclusive remote-control boundary. Full desktop input by an Administrator can bypass ADEGA-level power restrictions; strict OS-level enforcement is not delivered by RBAC alone.

## Agreed business rules

1. Each permanent account may register multiple devices but only one authenticated session is active at a time. Owner and Administrator may be signed in concurrently.
2. At most one active entertainment control lease exists across the system. Opening the app alone does not acquire or transfer control. Owner can preempt Administrator or Guest; Administrator can preempt Guest, not Owner. Guests require delegation. Administrative actions and social suggestions do not require a control lease.
3. Guest access is valid until the gathering ends, unless revoked or a shorter explicitly assigned limit applies. Extensions cannot outlive the gathering. Ending a gathering invalidates guest sessions, ends guest control, clears pending requests and disables Party Mode.
4. A permanent printed QR code identifies the guest web entry point, never a credential. Requests need explicit approval. Final hostname, DNS and trusted HTTPS setup are pending permanent-network design.
5. Party Mode is manually enabled/disabled by Owner or Administrator. Approved guests can submit and vote on requests only while Party Mode is enabled and permission permits. The local queue does not guarantee playback on Spotify.
6. No push notifications; pending requests are visible in app. Physical input is a fallback. Local operation does not require Internet access; streaming services do.
7. Guest access never includes unrestricted mouse, keyboard or desktop navigation. Delegated app launch, volume and playback are optional capabilities; use only safe, allowlisted adapters. Default guest permissions are social-only (proposed).
8. Owner-only audit history records important login, permission, session, control and power events; never credentials or typed text. Proposed retention: 30 days, subject to confirmation.
9. Automatic discovery must not imply trust. All commands are authenticated and authorised by the backend. No public backend exposure.

## Use case catalogue and requirement traceability

| ID | Use case | Primary actors | SRS references |
|---|---|---|---|
| UC-01 | Sign in / reconnect | Admin, Owner | FR-01,04,23 |
| UC-02 | Manage own devices | Admin, Owner | FR-02 |
| UC-03 | Switch active device | Admin, Owner | FR-03 |
| UC-04 | Sign out | Admin, Owner, Guest | FR-03,09 |
| UC-05 | View controller | Admin, Owner, Guest | FR-09 |
| UC-06 | Acquire available control | Admin, Owner | FR-09 |
| UC-07 | Release control | Admin, Owner, Guest | FR-09 |
| UC-08 | Take control from guest | Admin, Owner | FR-09 |
| UC-09 | Take control from Administrator | Owner | FR-09 |
| UC-10 | Request delegated control | Guest | FR-09 |
| UC-11 | Delegate control to guest | Admin, Owner | FR-06,09 |
| UC-12 | Invalidate previous session | Included behaviour | FR-03,09 |
| UC-13 | Launch approved application | Admin, Owner, authorised Guest | FR-10 |
| UC-14 | Operate pointer and scrolling | Admin, Owner | FR-11,13 |
| UC-15 | Enter text and keys | Admin, Owner | FR-12 |
| UC-16 | Adjust volume | Admin, Owner, authorised Guest | FR-14 |
| UC-17 | Control playback | Admin, Owner, authorised Guest | FR-14 |
| UC-18 | Switch or close application | Admin, Owner | FR-15 |
| UC-19 | Return to launcher | Admin, Owner | FR-16 |
| UC-20 | Start gathering | Admin, Owner | FR-07 |
| UC-21 | Request guest access | Visitor | FR-05 |
| UC-22 | Review pending requests | Admin, Owner | FR-20 |
| UC-23 | Approve guest access | Admin, Owner | FR-05,06 |
| UC-24 | Reject guest request | Admin, Owner | FR-05 |
| UC-25 | View active guests | Admin, Owner | FR-20 |
| UC-26 | Configure guest permissions | Admin, Owner | FR-06 |
| UC-27 | Extend guest access | Admin, Owner | FR-06,07 |
| UC-28 | Revoke guest access | Admin, Owner | FR-08 |
| UC-29 | End gathering | Admin, Owner | FR-07,08,17 |
| UC-30 | Invalidate all guest sessions | Included behaviour | FR-07,08,09 |
| UC-31 | Enable / disable Party Mode | Admin, Owner | FR-17 |
| UC-32 | Suggest a song | Admin, Owner, Guest | FR-18 |
| UC-33 | Vote for a song | Admin, Owner, Guest | FR-19 |
| UC-34 | View shared queue | Admin, Owner, Guest | FR-19 |
| UC-35 | Moderate music requests | Admin, Owner | FR-19 |
| UC-36 | Manage permanent accounts | Owner | FR-01,02 |
| UC-37 | Review audit history | Owner | FR-21 |
| UC-38 | Manage security configuration | Owner | FR-21; NFR-06 |
| UC-39 | Inspect and manage services | Owner | NFR-05,09 |
| UC-40 | Shut down computer | Owner | FR-22 |
| UC-41 | Restart computer | Owner | FR-22 |
| UC-42 | Manage system settings | Owner | NFR-09 |
| UC-43 | Confirm power operation | Included behaviour | FR-22 |
| UC-44 | Power on remotely (future) | Owner | Future scope |

FR-24 is a cross-cutting offline constraint rather than an independent user goal. FR-04 and FR-23 are covered in the reconnect flow. Other cross-cutting NFRs are verified through integration and performance tests.

## Critical use case scenarios

### UC-01 / UC-03 — Sign in and switch device
**Preconditions:** permanent account exists; trusted local backend is reachable.  
**Main flow:** discover or select a paired server; verify server identity; authenticate; if another device is active, offer explicit switch confirmation; atomically invalidate previous session and release its lease; issue a new session; present home screen.  
**Alternatives:** invalid credentials or untrusted server: deny; switch declined: preserve previous session; server unreachable: offline state, no commands queued.  
**Postcondition:** at most one active session per account. No control lease is automatically granted.

### UC-09 — Owner takeover
**Preconditions:** authenticated Owner; Administrator owns control.  
**Main flow:** Owner requests takeover; server serialises the transfer, checks priority, revokes old lease, releases held input state, issues a new lease generation; both clients refresh state.  
**Alternatives:** expired session: deny; concurrent transfer: re-evaluate under lock; unavailable backend: no change.  
**Postcondition:** one controller; stale commands rejected at execution, not just receipt.

### UC-14 — Operate pointer
**Preconditions:** authenticated Owner or Admin with valid lease; graphical session available.  
**Main flow:** phone sends bounded relative motion/click/scroll events; backend validates type, range, permissions and lease; rate-limits and coalesces motion; ordered input adapter executes events.  
**Alternatives:** lost lease or connection: stop input and release held mouse buttons/keys; display unavailable: return explicit error; Guest: deny.  
**Postcondition:** only authorised input changes the desktop. No raw typed content or motion logging.

### UC-21 / UC-23 — Request and approve guest access
**Preconditions:** active gathering; guest entry point reachable.  
**Main flow:** Visitor scans fixed QR, enters display name, receives a private pending request handle; Admin opens pending requests, selects permissions and optional shorter limit, approves; guest polls status and exchanges the approved request once for a session.  
**Alternatives:** request rejected, expired, gathering ended, duplicated or rate-limited: no session.  
**Postcondition:** approved guest session bound to gathering; default social permissions, no control lease. Name alone does not establish identity.

### UC-11 — Delegate control
**Preconditions:** active guest session; approved entertainment permissions; acting Admin or Owner holds control or is authorised to preempt current controller.  
**Main flow:** select guest, grant specific permissions, transfer lease atomically and update state.  
**Alternatives:** Owner holds lease and Admin requests transfer: deny; guest access revoked: deny.  
**Postcondition:** one guest controller with restricted actions only. Social requests remain independent.

### UC-29 — End gathering
**Preconditions:** Owner/Admin; active gathering.  
**Main flow:** confirm end; mark gathering closed, revoke associated guest sessions and pending access requests, release guest lease, disable Party Mode, clear pending music requests and record audit event.  
**Alternatives:** already closed: idempotent success; transaction failure: roll back.  
**Postcondition:** no associated guest can send commands or submit votes. Permanent users remain signed in. Approved queue history policy remains to be specified.

### UC-32 / UC-33 — Suggest and vote for music
**Preconditions:** active gathering and Party Mode; authorised user.  
**Main flow:** submit song title/artist or approved provider reference; store request; other authorised users view and vote; Admin moderates.  
**Alternatives:** duplicate vote, expired session, Party Mode disabled or rate limit: reject.  
**Postcondition:** local queue updated without transferring control; playback integration is not assumed.

### UC-40 — Shutdown
**Preconditions:** authenticated Owner; authorised power operation.  
**Main flow:** display confirmation; revalidate role and session; write audit event; call narrowly authorised OS power adapter; return acknowledgement if possible.  
**Alternatives:** cancelled: no change; Admin/Guest: deny; power adapter unavailable: return error.  
**Postcondition:** shutdown requested; no arbitrary privileged shell execution. Whether Owner-only power requires additional OS hardening is an open security decision.

## Acceptance scenarios (planned, not executed)

| Test | Expected outcome |
|---|---|
| AT-01: Owner signs in on second registered device | Old token and lease invalidated after confirmed switch |
| AT-02: Concurrent control claims | At most one valid lease |
| AT-03: Admin attempts takeover of Owner | Denied |
| AT-04: Owner takes control from Admin | Old commands rejected, including queued commands |
| AT-05: Guest scans QR without approval | No remote privileges |
| AT-06: Guest calls mouse endpoint directly | Denied by backend |
| AT-07: Guest votes while another user controls TV | Allowed if Party Mode and permission active |
| AT-08: Gathering ends | All guest tokens and pending requests invalidated |
| AT-09: Admin calls shutdown endpoint | Denied |
| AT-10: Network lost during mouse drag | Held input released after timeout |
| AT-11: Internet absent, LAN available | Local control works; online services may fail |
| AT-12: Wrong server advertises same service name | No automatic trust or credential disclosure |

## Open design decisions

- Explicit switch confirmation, social-only guest defaults, power confirmation and guest revocation after backend restart are conservative proposals, not final user-approved rules.
- Maximum gathering duration, optional shorter guest expiry, stale control timeout and audit retention require policy definitions.
- Device trust bootstrap, HTTPS/certificate handling for guest browsers, stable QR address, rate limits and WebSocket transport need detailed design.
- Guest app-launch safety requires validating what the app adapter can actually expose; no guest access to arbitrary GUI input.
- Owner-only shutdown is an ADEGA application rule, not a guarantee against desktop or physical input bypass.
- The legacy shared-PIN remote, Yatse and Spotify Connect must be considered during migration. The old remote must not remain a guest-accessible bypass.
- Android/guest app UI, database schema, API contracts and performance tests are not yet implemented.

## Notation

The four PlantUML diagrams in `../uml/` use actor generalisation and mandatory `<<include>>` relationships. Authentication/authorisation preconditions are recorded in text instead of drawing a login dependency for every operation. Use case diagrams describe behaviour at the boundary, not database or process design.
