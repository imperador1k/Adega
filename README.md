# ADEGA Remote

ADEGA lets you control a Linux kiosk from an Android phone over a local network. The Android app sends input over TLS, and the Linux host checks which session is allowed to control the kiosk.

**Android status** · The app is a 1.0 release candidate. See the [installation and release guide](docs/releases/README.md) and [validation report](docs/releases/VALIDACAO.md) in Portuguese.

## Keeping the controls responsive

The phone periodically renews its right to control the kiosk. A slow renewal used to make the controls flicker. The [Android view model](app/src/main/java/pt/adega/mobile/ui/AdegaViewModel.kt) handles background renewals separately from taps. The [synchronisation tests](app/src/test/java/pt/adega/mobile/ui/SyncTest.kt) delay a renewal and check that a tap runs exactly once. They also verify that queued input is discarded if control changes hands.

## Linux host installation notes for v0.9.8

The following instructions and limitations describe the original Acer kiosk setup. For current Android builds, use the release guide above.

Patch for the validated v0.9.7.1 Android and v0.9.6 kiosk bridge / v0.9.7 TLS. No Android changes, no database migrations, no new certificates. No autologin or LightDM changes.

### Install on Acer

1. Keep the ADEGA kiosk session active and close the Android app. Stop both manually running Acer processes (`kiosk_server` and `identity_tls.py serve`) with Ctrl+C in their respective SSH terminals. Do not stop the launcher. Keep an administration SSH session open.
2. Extract this ZIP in a fresh directory, as imperador1k.
3. Run `bash install_autonomous.sh`. Do not run the script itself with sudo; it requests sudo for the specific privileged operations. It refuses to overwrite an existing installation or bind competing services.
4. Check `bash install_autonomous.sh status`. If the supervisor says NOT READY, check the active kiosk seat and network. `active (running)` alone does not mean that the child server is ready.
5. Check `curl http://127.0.0.1:8766/api/v2/kiosk/health` and `curl --noproxy '*' --cacert ~/.adega-identity-tls/ca.pem --resolve adega.home.arpa:9443:127.0.0.1 https://adega.home.arpa:9443/api/v2/kiosk/health`.

### Behaviour

Two owner user systemd services supervise the existing core and TLS gateway. Linger keeps their manager running without SSH. tmpfiles recreates the bridge directory at boot. The core only starts when the local X11 kiosk session is active and a socket owned by the kiosk exists; the existing core also verifies the peer and pings it. The supervisor stops/restarts the core on session/socket changes, so startup resets exclusive-control leases. The TLS service follows the unique RFC1918 IPv4 on the lowest-metric default-route interface; if no unique address is available, it waits, rather than binding a public address or all interfaces. On a network change it restarts the TLS gateway with the new IP and the same certificate. The app still needs the correct IP configured manually. The TLS listener may remain available during maintenance, but the core child should stop; the app will see a communication error. Polling is not an instantaneous security barrier; the existing separate X11 session and peer-authenticated bridge are still required.

### Logs and rollback

`journalctl --user -u adega-kiosk-core -u adega-kiosk-tls -n 60 --no-pager`

`bash install_autonomous.sh rollback` disables the new services, removes the new files, and restores the previous linger setting. The existing bridge directory is retained for the manual pilot until reboot. The legacy XFCE/PIN services and autostart intentionally remain disabled; do not re-enable them. After rollback, use the v0.9.7 manual commands again, and after reboot recreate the bridge directory using the v0.9.6 instructions.

### Tests and limits

21 automated tests: IP selection, session eligibility, actual Unix socket metadata, mocked child shutdown on session/network change. Bash syntax and ss filter checked. No real Arch systemd/LightDM installation or reboot tested here. Not an absolute kiosk security boundary. Do not grant guest unrestricted input before validating isolation, command fencing and maintenance. No router port forwarding. Android still debug. Discovery is not implemented.
