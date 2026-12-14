# ADEGA v0.9.9 — Guest Remote Control

Incremental patch for v0.9.8 + Android v0.9.7.1. No changes to the kiosk launcher, TLS identity, user units or Android dependencies. Only `kiosk_server` enables guest control; the legacy personal-XFCE entrypoint remains disabled for this feature. The additive SQLite `guest_remote_grants` table is created automatically at kiosk core startup. Existing permissions and sessions remain intact. Guests never inherit permanent-account credentials.

## Policy

- Host (Owner/Admin) must explicitly enable REMOTE_CONTROL for each approved guest; disabled by default. Grant lasts for the active guest access, not an administrative login. Only a single generation of the global lease is valid. Owner > Admin > guest, peers cannot preempt one another. Lease heartbeat every 10 seconds, expiry after 30 seconds; guest app stops renewal in background. Removing permission terminates the current lease in the same transaction. Revocation, expiry and gathering termination prevent further input. Existing WebSocket authorizations are checked for every action. In-flight effects cannot be undone.
- Guest uses the same touchpad and keyboard, plus return to ADEGA. Direct application launching, media and volume endpoints are not enabled by this grant; existing individual media permissions remain accessible in the social screen when no lease is held. Keyboard key allowlist and bounds are unchanged.
- Full interactive input can navigate whatever the kiosk user can access, including app-internal browsers, file dialogs and sign-out. This is a trusted-guest feature, not a sandbox against malicious people. No guest access to owner credentials or owner graphical session is intended. Verify maintenance isolation locally before granting. No drag/held button support yet.

## Installation

1. Close both mobile clients. Copy this ZIP to the Acer and extract into `~/adega-v099-patch`.
2. While logged into the graphical `adega-kiosk` session, SSH as imperador1k and run `bash ~/adega-v099-patch/install_guest_remote.sh`. It preserves a consistent SQLite backup and six old backend files under `~/.local/state/adega-guest-remote-v099` (private; do not share). It stops and starts only the two v0.9.8 kiosk services.
3. Run `bash ~/adega-v099-patch/install_guest_remote.sh status`; expect `guest_remote:true` from health after the core is ready. `active` supervisors alone do not prove readiness.
4. Extract ZIP to Windows project root (overwriting only included files). Compile with `./gradlew.bat :app:assembleDebug` and install on both physical phone and emulator. Keep secure mode with saved current IP. Emulator and phone must reach the same server. Do not copy a new CA or run init.
5. Host opens Social, starts gathering, approves guest. Guest refreshes to redeem access. Host opens permissions and checks Touchpad e teclado (pessoa de confiança). Guest refreshes, taps Abrir comando, then Assumir. Host can assume control even while guest holds it. Revoke the grant, confirm no more input; test new grant and gathering termination. Test maintenance transition with no remote input to personal session.

## Rollback

Run `bash ~/adega-v099-patch/install_guest_remote.sh rollback` on Acer. This restores previous backend code and clears the new grants without restoring a stale DB backup. The additive empty table stays harmless. The old Android v0.9.7.1 sources may be restored with the previous packages; the new guest checkbox is hidden when backend capability is absent.

## Validation

17 new Python tests passed, including a real localhost WebSocket connection with a simulated adapter and revocation. 81 previous guest/social/control/WebSocket/remote tests passed. 24 Kotlin priority model assertions passed. Shell syntax and Python compilation checked. Full Android build, HTTP Flask routes and systemd deployment are not tested in this environment. No hardware/X11 tests were performed. Drag and drop is intentionally deferred until safe held-button cleanup is implemented.
