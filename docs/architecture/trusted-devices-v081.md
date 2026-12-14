# ADEGA v0.8.1 — Trusted devices (development)

## Scope
An optional remembered session on the Android debug client, for the existing secure Wi-Fi endpoint only. USB and emulator remain memory-only. No schema migration, certificate replacement or new account initialization is needed. The HTTP health version stays `0.6-dev` for protocol compatibility; `trusted_device_resume: true` advertises the new capability.

## Protocol
1. Password login retains the existing single-session confirmation. The response includes a random device credential, session identifier and access token. A user who selects **Lembrar este dispositivo** stores these in an AES-256-GCM encrypted file in Android's no-backup directory; the key is generated in Android Keystore. No password is stored.
2. On foreground startup after process death the app calls `GET /api/v2/auth/me` using the saved token over HTTPS. Only a valid session matching the saved session and device identifiers is accepted. Login does not acquire remote control.
3. If the token is no longer authenticated, `POST /api/v2/auth/resume` accepts JSON containing `session_id`, `access_token`, `device_id`, `device_credential`. Both secrets are checked against server-side verifiers. Renewal is permitted only for the latest naturally expired session of an active, unrevoked device and account. The window is 30 days after its normal eight-hour expiry. Both secrets rotate and the old record cannot be replayed. A new lease must be explicitly requested.
4. A replaced, signed-out or superseded session cannot renew, even if a newer session has subsequently expired. Transaction serialization and the existing partial unique index enforce one active session per account. The insertion order of historical sessions is used as the supersession check; do not delete session history or rebuild/reorder it without revisiting this invariant.
5. A lost network or TLS failure preserves local credentials and allows a retry. Definitive renewal rejection clears them. A deliberate logout removes local credentials even if the server cannot be reached; in that case the server revocation is unconfirmed and its existing session may need explicit replacement.

## Limitations
This is still a private development build. IP and certificate remain fixed. No discovery, new device management screen, biometric unlock, guest access or certificate rotation is introduced. Device loss requires explicit password login and replacement (or manual server-side device revocation). Use a locked phone. A lost response during token rotation can require password login again; no retry of side-effecting commands. Android build and Keystore behavior must be validated on hardware. No secrets are included in this package.
