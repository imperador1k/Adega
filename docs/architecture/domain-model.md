# ADEGA — Domain model

Version 0.1 · 2026-12-13 · Design draft (not implemented)

Extends `../requirements/use-case-specification.md`. The previous package remains unchanged. Scope: MVP identity, remote control and entertainment; release 1.1 social features. The public website, remote Internet access, Wake-on-LAN and IoT remain deferred.

## 1. Ubiquitous language

- **Account**: permanent identity (Owner or Administrator). A Guest is not a permanent account.
- **Device**: registered client belonging to one permanent account; registration is distinct from authentication. A browser guest uses an ephemeral client identity instead.
- **Session**: revocable authenticated access for one client; permanent sessions reference an account and registered device; guest sessions reference GuestAccess instead.
- **Gathering**: social event with explicit start/end. It defines the outer lifetime of guest access.
- **AccessRequest**: pending visitor request, not a credential for remote operations. A private random handle is used for polling and one-time redemption.
- **GuestAccess**: approved temporary identity and delegated permissions, associated with exactly one gathering.
- **ControlLease**: revocable exclusive right to send entertainment commands; independent of login and social participation.
- **Party Mode**: manually enabled feature within an active gathering, not a separate user or session.

## 2. Entities and value objects

Attributes are conceptual, not a SQL schema. All IDs are opaque and timestamps UTC. Optional fields marked `?`.

| Entity | Attributes | Responsibility |
|---|---|---|
| Account | id, role, displayName, passwordHash, status, createdAt | Permanent identity, role and availability; Owner protected |
| Device | id, accountId, label, credentialVerifier, registeredAt, revokedAt? | Remember registered clients; no plaintext credential storage |
| Session | id, accountId?, deviceId?, guestAccessId?, tokenVerifier, status, issuedAt, expiresAt, endedAt?, reason? | Authenticate a single client; revoke or expire |
| Gathering | id, title, createdBy, startedAt, endedAt?, status, partyModeEnabled | Define social access boundary |
| AccessRequest | id, gatheringId, displayName, handleVerifier, state, requestedAt, expiresAt, reviewedBy?, guestAccessId? | Request, approve, reject or redeem once |
| GuestAccess | id, gatheringId, displayName, approvedBy, permissions, approvedAt, expiresAt?, revokedAt? | Authorise temporary guest; expiry cannot exceed gathering lifetime |
| ControlLease | id, sessionId, generation, grantedAt, deadline, endedAt?, endReason? | Exclusive remote control; detect stale commands |
| EntertainmentApplication | id, label, enabled, supportedActions, guestSafeActions | Allowlisted application catalogue; adapter mapping outside domain |
| MusicRequest | id, gatheringId, submitterSessionId, title, artist?, providerRef?, status, createdAt | Local song request, not guaranteed provider playback |
| Vote | requestId, participantKey, createdAt | One vote per participant per request; permanent account ID or GuestAccess ID survives device switching |
| AuditEvent | id, actorRef?, eventType, targetRef?, outcome, occurredAt | Important security and admin events only |

Value objects: Role (OWNER, ADMIN), Permission (SUGGEST_MUSIC, VOTE_MUSIC, VIEW_QUEUE, VOLUME, PLAYBACK, LAUNCH_SAFE_APP), SessionStatus, GatheringStatus, RequestStatus, LeaseEndReason. Guest is a derived principal type, not a permanent role stored on Account. No guest permission for raw desktop input, power, account or service administration.

## 3. Aggregates and services

Identity aggregate: Account with registered Devices. Session lifecycle is managed independently, with account/device integrity checks in one transaction on device switch. Gathering aggregate: Gathering plus lifecycle of access requests and GuestAccess; music requests and votes are separate records scoped to it. Control aggregate: one system-wide ControlState (current lease or empty, monotonically increasing generation). Use domain services when rules span aggregates.

| Service | Responsibility |
|---|---|
| IdentityService | Sign in, device registration/revocation, confirmed session replacement |
| PermissionPolicy | Evaluate role, guest grant, gathering, operation and feature state |
| GatheringService | Start/end event, approve/revoke/extend guest access, toggle Party Mode |
| ControlManager | Acquire, delegate, preempt, renew/release lease; serialize command authorization and dispatch |
| EntertainmentService | Validate actions and invoke allowlisted adapters |
| MusicRequestService | Submit, moderate, vote, read queue |
| AuditService | Record selected events without secrets or typed text |

Repositories are interfaces at the application/domain boundary; SQLite is an infrastructure implementation. OS input, audio, process and power adapters are not domain entities. Do not model each mouse movement as a persistent record.

## 4. Invariants and enforcement

1. Exactly one protected Owner is provisioned; initially one Admin (father). Neither guest nor Admin may manage permanent accounts. Owner recovery/provisioning procedure is still to be designed.
2. A permanent session references one account and a device belonging to it; a guest session references one GuestAccess and no permanent account/device. A session must not combine both identity types. Validity also depends on parent records, not just stored status.
3. At most one active permanent session per account and one active guest session per GuestAccess (latter is a proposed simplification). Register multiple devices; switch only after explicit confirmation; old session and lease invalidated atomically. Reconnect never steals a session from a different device silently.
4. At most one active gathering (proposed for one physical space). Party Mode requires an active gathering; guests can participate in social actions only with permission and enabled Party Mode. Closing the gathering revokes guest access, sessions, pending access/control requests, guest lease and pending music requests, disables Party Mode, preserves permanent sessions. Already closed is idempotent.
5. At most one active lease globally. Opening the app is read-only. Owner may preempt Admin or Guest; Admin may preempt Guest, not Owner; guests only receive explicit delegation and may request it. Releasing is restricted to the holder or authorised revocation. Delegation by Admin must not bypass an Owner lease. A lease does not grant extra permissions.
6. Every controlling command checks authenticated session, current role/grant, parent state, valid lease and matching generation. Administrative and social actions check their own permissions but do not require a lease. Reject stale queued actions before dispatch. Serialize transfer and command dispatch via a single control executor/lock, not merely a database check before an asynchronous queue. Already executed external effects cannot be undone. Release held keys/buttons on transfer, revocation, disconnect or watchdog expiry; clear stale input queue.
7. Default guest rights proposed: suggest, vote and view queue during Party Mode; no direct control unless delegated and explicitly permitted. Guest-safe adapters must be verified; disable unsafe app launch. Guests cannot receive raw mouse/keyboard through any API.
8. Guest access valid until gathering end unless revoked or an explicitly shorter expiry is set; an extension cannot reopen closed/revoked access. Request redemption is once only, private handle separate from public QR. Request and token verifiers are never logged.
9. Owner-only dedicated power operations require confirmation and narrowly authorised adapter; Admin unrestricted desktop input can still bypass app-level power rules. Physical controls, Spotify Connect and Yatse are outside the lease boundary. Legacy shared-PIN API must be retired before guests use the system.
10. No credentials in Git, audit logs, QR or discovery. Local controls work with LAN but no Internet. Discovery is not authentication.

## 5. Lifecycle policy proposals

| Item | Proposed behaviour | Status |
|---|---|---|
| Control lease | 30 s connection watchdog with 10 s heartbeat while controlling; expire on loss, no automatic reacquisition | Needs validation on actual network |
| Held input | Short independent watchdog (e.g. 2 s), renew while held; release on disconnect/transfer | Needs measurement |
| Session lifetime | Permanent session bounded; trusted-device reauth/refresh policy to be specified separately | Open |
| Guest request | Pending/redeem window bounded (suggest 5 min per stage) | Proposal |
| Gathering | Explicit end; optional safety ceiling not decided | End agreed; ceiling open |
| Backend restart | Reset leases and revoke guest access/requests; require fresh gathering; permanent reconnect policy separate | Conservative proposal |
| Audit retention | 30 days, Owner-only | Proposal |
| Music requests at end | Cancel pending; retention of approved records not decided | Open |

Timeouts use monotonic clocks for live input and persisted UTC for durable expiration. A timeout is a safety condition, not a notification. No push notifications.

## 6. Traceability and planned tests

| Domain area | Use cases | Test |
|---|---|---|
| Identity/session | UC-01–04,12 | Concurrent logins produce at most one active session; old token and lease rejected; cancelled switch preserves old session |
| Control | UC-05–11 | Concurrent claims serialize; priority matrix; stale generation and unauthorized delegation denied |
| Input/entertainment | UC-13–19 | Guest mouse denied even with lease; disconnect releases held input; out-of-range event denied |
| Gathering/access | UC-20–30 | End vs approval race cannot leave an active guest; repeated redemption denied; revocation blocks subsequent commands |
| Party Mode | UC-31–35 | Disabled mode denies social writes; duplicate vote denied even after device switch; no lease needed for voting |
| Administration | UC-36–43 | Admin power/account changes denied; audit excludes secrets and raw input |

No tests have been executed; this is a design document.

## 7. Diagrams

- `../uml/05-domain-class.puml`: entities, associations and multiplicities.
- `../uml/06-session-state.puml`: authenticated session lifecycle.
- `../uml/07-gathering-state.puml`: gathering and Party Mode lifecycle.
- `../uml/08-control-lease-state.puml`: individual lease lifecycle; global exclusivity is an invariant, not a state of one lease.
- `../uml/09-access-request-state.puml`: pending approval and one-time redemption.

Next step: relational schema and transaction boundaries, followed by sequence diagrams and API contract. Secure transport and device trust are prerequisites to deploy guest access, not yet implemented.
