# ADEGA v0.10 — Automatic Discovery

Requires the working v0.9.9 Android client and v0.9.8 autonomous services. The existing CA, server identity `adega.home.arpa`, databases, permissions and launcher remain unchanged. No new Gradle dependencies.

## Installation on Acer (imperador1k)

Install Avahi if needed (`sudo pacman -S --needed avahi`), start/enable `avahi-daemon.service` with `sudo systemctl enable --now avahi-daemon.service`, then run `bash install_discovery.sh` from the extracted patch. The separate user service checks the primary private IPv4, active kiosk socket/session, and HTTPS kiosk health with the existing CA. It advertises `_adega._tcp` on port 9443 using Avahi. Its TXT record contains the IPv4 address and protocol number; no credentials. It withdraws/restarts the announcement when readiness/address changes (periodic checks, not instantaneous). The system Avahi daemon may announce other system services according to its own configuration.

`bash install_discovery.sh status`; `journalctl --user -u adega-discovery -n 40 --no-pager`. To revert: `bash install_discovery.sh rollback` (only removes discovery files; does not disable Avahi or alter existing backend services).

## Android

Extract the same patch into the existing Android project. Keep the existing public CA resource and SDK setting. Build `./gradlew :app:assembleDebug` (Windows `gradlew.bat`). On first foreground entry in secure mode, the client validates the stored address without credentials. If it is unavailable, Android NSD looks for compatible services, resolves candidates serially, and checks their HTTPS pilot and kiosk health using the existing CA and TLS server name. Only a verified endpoint is saved. Saved login can then be restored normally. The explicit discovery button retries at the login screen. Discovery does not change an authenticated session or bypass permission checks. Manual IP and secure SSH/USB tunnels remain available. No full Android SDK or Avahi daemon was available for integration testing here; test on physical hardware. Some hotspots and emulator networks do not pass mDNS. IPv4 only; discovery is local and is not a remote access mechanism. If changing networks during an authenticated session, reconnect from the login screen/reopen the app process; no transparent live-session migration is implemented.

## Checks

11 Python tests (including five real local TLS probes), 14 pure Kotlin discovery candidate checks, installer shell syntax. Run `python -m unittest discover -s tests -p test_discovery.py` from the cumulative project root containing the original `deployment/autonomous.py` and `deployment/identity_tls.py`. The Python tests use temporary certificates, never the deployed CA. Android NSD integration and real Avahi advertising are pending physical validation.
