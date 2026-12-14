# ADEGA v0.7 — Private Wi-Fi pilot

Status: development pilot, no production or guest use. The validated v0.6 backend and database remain unchanged. A separate TLS gateway forwards only to loopback REST 8766 and WebSocket 8767, on LAN ports 9443 and 9444. The Android debug client trusts a locally generated CA only for the configured IP. No HTTP fallback is used by Wi-Fi mode. USB and emulator remain explicitly selected development alternatives.

## Installation

1. Extract the patch at the Android project root. Transfer only `deployment/lan_tls.py` to `~/adega-pilot-v06/lan_tls.py` on the Acer over existing SSH.
2. On Acer: `python ~/adega-pilot-v06/lan_tls.py init --host 192.168.1.88`. Run once. No accounts or database are changed. OpenSSL must be installed. Keep the private key in `~/.adega-lan-tls/`; never transfer it. The temporary CA signing key is discarded. The server certificate is valid for 365 days.
3. Run `systemd-run --user --unit=adega-lan-tls --collect /usr/bin/python "$HOME/adega-pilot-v06/lan_tls.py" serve --host 192.168.1.88`. The v0.6 pilot must still be running. Do not start a second backend.
4. From the project root on Windows: `New-Item -ItemType Directory -Force .\app\src\debug\res\raw | Out-Null`, then `scp imperador1k@192.168.1.88:~/.adega-lan-tls/ca.pem .\app\src\debug\res\raw\adega_lan_ca.pem`. Verify the SSH host as usual. This is a public CA certificate, not a private key. The build intentionally fails if it is missing.
5. Assemble debug with existing SDK 37 and OkHttp dependency. Choose Wi-Fi on login, grant local network permission and test on the same trusted Wi-Fi. End previous session before updating or use explicit session replacement.

## Constraints and rollback

The IP is fixed to 192.168.1.88 for this pilot. DHCP reservation is advised. If the IP changes, generate a fresh certificate directory with `--dir`, update the address in PointerCadence.kt and adega_debug_network.xml, and redistribute the new public CA. No hostname discovery, persistent pairing, automatic startup or outside access yet. Avoid exposing ports via router, UPnP, Tailscale routes, or guest Wi-Fi. Limit network access with the local firewall if appropriate. TLS does not isolate a compromised host; the existing backend's development authentication/rate limits still apply. The proxy uses a shared 24 active established-connection limit and timeouts, not a full DoS protection system. Use test accounts. The backend remains a development server. Legacy USB mode retains loopback cleartext as before.

Stop the gateway with `systemctl --user stop adega-lan-tls.service`. Select USB and restore the existing SSH/ADB forwards if needed. No database migration or backend restart required. Gateway start is transient; after reboot manually start the v0.6 pilot and gateway until permanent deployment is implemented.

## Tests

Eight Python gateway tests passed in Linux: trusted HTTPS using a minimal local HTTP upstream, wrong CA, wrong IP, cleartext rejection, authenticated WSS through the actual v0.6 input server with simulated execution, public address rejection, no certificate directory overwrite, CA key removal. Eight Kotlin endpoint checks passed. Android build, Android platform certificate validation and physical network tests pending.
