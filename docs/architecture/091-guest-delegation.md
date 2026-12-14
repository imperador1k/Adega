# ADEGA v0.9.1 — Guest Delegation

Incremental patch on v0.9, with existing schema and account authentication unchanged.

## Authorization

The host can grant or revoke VOLUME, PLAYBACK, LAUNCH_SAFE_APP, SUGGEST_MUSIC and VOTE_MUSIC for each redeemed guest. Remote capabilities default to off. VIEW_QUEUE remains available. Guests still cannot authenticate on permanent account endpoints or acquire desktop leases. `POST /api/v2/social/guest/action` requires the existing guest token, matching active gathering, unexpired/non-revoked session and guest access, and exact action-specific permission. The operation validates arguments using the remote engine validator. Only volume/mute, media transport, and launching spotify/youtube/kodi are allowed. No arbitrary app, pointer, keyboard, home or system operation. Grant/revoke, dispatch and normal control acquisition share the identity database's serialized transaction. Any active permanent controller blocks guest commands. A global 500 ms interval bounds guest actions; playback keys target the OS media session, not a guaranteed particular player. Already executed actions cannot be undone by revocation. Actions are not automatically retried. Launch requests do not confirm an application opened successfully. Grants and revocations are audited; input is not logged.

## Installation

Extract to the existing ADEGA project, backup the two backend modules, stop adega-secure-lan and adega-core, copy backend/core_v2/social.py and server.py to ~/adega-pilot-v06/backend/core_v2, then restart core and secure-lan. No database migration or init. Health field: guest_delegation=true. Compile and install Android over the existing installation; retain the certificate and current Gradle dependencies. Keep existing service configuration.

## Acceptance

Use phone as Owner/Admin, emulator in secure Wi-Fi mode as guest. Start gathering, request and approve access; grant VOLUME only and confirm after refresh that the guest sees volume but no playback/app controls. Release permanent controller, test volume; acquire permanent control and check guest is blocked. Revoke volume and confirm it disappears. Grant playback and launch independently. Terminate gathering and confirm token is invalid. The Android UI and physical OS effects require device validation. The new tests use a recording adapter.

## Later scope

Spotify catalog search via server-side Client Credentials, separate host playback OAuth, provider_ref already in schema, check current Spotify tier and terms before wider guest use. Unrestricted X11 input cannot be safely confined to individual applications; any trusted full-control delegation requires explicit separate design, preferably an isolated desktop/kiosk, revocation and exclusive lease. UI redesign deferred.
