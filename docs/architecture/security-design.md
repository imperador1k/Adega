# ADEGA — Security architecture
2026-12-14 · Draft 0.1 · Private local-first system

## Scope and trust boundaries
The Acer hosts the existing PoC (8765) and an isolated identity prototype (127.0.0.1:8766). The new prototype has no Linux command endpoints. Do not expose it on LAN or Tailscale, install it as a service or migrate the live PoC yet. The public website is independent. A private IP or mDNS result is not authentication. Segregate guest Wi-Fi from management devices; permit only the intended guest HTTPS entry point when ready. Do not expose SSH, Kodi RPC or the legacy shared-PIN API to guests. Rotate the exposed legacy PIN before further use; retire the shared-PIN control path before enabling guests.

## Identity
Exactly one protected Owner and one initial Administrator, distinct passwords. Guests never receive permanent accounts. Password verification uses salted PBKDF2-HMAC-SHA256 with 600,000 iterations in this prototype, to be benchmarked on the Acer and reassessed against current OWASP guidance. Prefer Argon2id for production if resources and dependency support allow. Tokens and device credentials contain 256 random bits and are persisted only as SHA-256 verifiers. No secrets in URLs, Git, audit or access logs. The prototype uses an eight-hour absolute session limit and requires the password even for a registered device; automatic reauthentication is not implemented. Store device credentials and tokens encrypted using an Android Keystore-backed key; do not put them in ordinary preferences, backups or logs. Design a rotating device credential and explicit device revocation before trusted reconnect. Login conflict requires explicit confirmation using the current active session ID, not a blind boolean. A stale confirmation fails.

## Transport and discovery
Design target: TLS for every credential or command on the network; WSS for live input. Android NSD/mDNS can locate the endpoint, but verify server identity using an authenticated pairing step (local display fingerprint or QR) and a trusted certificate. Never accept all certificates or disable hostname checks. A private CA or pinned local certificate for native clients and a separately browser-trusted HTTPS guest hostname are candidate approaches; browser trust and stable DNS are unresolved deployment choices. Permanent printed QR contains only the guest URL, not a secret. The debug path uses loopback/SSH forwarding; no blanket cleartext permission in release Android. Review local network permissions for target SDK. Waitress serves the existing WSGI prototype but does not implement WebSocket handling; evaluate a single ASGI deployment (e.g. FastAPI/Starlette) or supported WebSocket transport before implementing real-time input. No second public service required.

## Authorization and concurrency
RBAC + per-guest grants, validated on every request. Session validity includes expiry, account/device status and guest parent gathering. Exclusive control lease is independent of authentication. Owner may preempt Admin or Guest; Admin may preempt Guest, never Owner. Guest control explicitly delegated. No raw pointer, keys or arbitrary process launch for Guest even with a lease. An allowlisted action may still expose desktop functionality; disable it for guests until verified. All mutating control operations and external command dispatch share a serialized executor; use a generation fence and recheck at execution. Release held buttons/keys on transfer, disconnect, timeout and shutdown. Proposed heartbeat 10 s, lease timeout 30 s, held-input timeout 2 s; validate empirically. Drop stale motion packets; do not retry non-idempotent input blindly. Never pass user data to shell=True. No root backend. Owner-only power adapter requires narrow privileges and confirmation; Admin with full desktop input can still bypass app-level power restrictions. Yatse, Spotify Connect and physical input remain outside arbitration unless separately restricted.

## Guest/social lifecycle
Permanent QR resolves join page. Visitor receives private high-entropy request handle; approval and redemption are transactional and once only. No push notifications; poll or sync state while open. Guest lifetime bounded by gathering, explicit revocation or shorter expiry. End gathering revokes sessions/leases, cancels pending requests, disables Party Mode. Proposed conservative restart: close gatherings/revoke guests and clear leases, retain permanent devices; permanent session recovery policy pending. Party queue is local; no claim of Spotify integration. Browser guest transport and credential mechanism require separate CSRF/XSS review (prefer Secure HttpOnly SameSite cookies with CSRF protection when using cookies).

## Threats and mitigations
| Threat | Control |
|---|---|
| Guessing login | Rate limits; prototype global 10 attempts/minute in process only, not production-ready; production per-identity/source and bounded concurrency |
| Stolen token | TLS, verifier storage, bounded expiry, revocation, secure device storage |
| Concurrent logins | BEGIN IMMEDIATE + partial unique index + confirmation bound to active session |
| Stale pointer command | Generation fence, serialized dispatch, input watchdog |
| Guest bypass | Server-side authorization, no raw input, retire PoC, network separation |
| Rogue local server | Authenticated trust bootstrap and TLS, not discovery alone |
| Malicious input | Strict schema, size/rate limits, allowlist, no shell interpolation |
| Leaked audit | Owner-only access; never log raw keyboard, credentials or every command; 30-day retention proposed |

## Release gates
Identity milestone: unit tests, API integration tests, no network exposure. MVP: secure server pairing, secure transport, credential lifecycle, error handling, control manager, safe Linux adapters, watchdog, concurrency and latency tests. Guest release: HTTPS on browser, retire PoC, verify network separation, guest permissions and gathering revocation race tests. Remote access and Wake-on-LAN are later work. Owner-only power is app-level until stronger OS isolation is designed.

References: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html ; https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html ; https://developer.android.com/privacy-and-security/security-config ; https://flask.palletsprojects.com/en/stable/deploying/waitress/
