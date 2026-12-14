# ADEGA v0.9.7 — Secure Connection

Incremental update over Android v0.9.1 and Acer kiosk bridge v0.9.6. No database or launcher change. The new gateway keeps the same TLS forwarding logic, but creates a new local CA and a server certificate for the logical DNS identity `adega.home.arpa`. The app uses a private, explicitly configured IPv4 address with OkHttp DNS mapping, preserving normal TLS hostname verification and the app-specific CA. No DNS server, host file or mDNS resolution is needed. The private key remains on Acer. This is not a public Internet service.

## Setup

1. Copy `deployment/identity_tls.py` to `~/adega-pilot-v06/identity_tls.py` on Acer. As imperador1k (not sudo), run `python ~/adega-pilot-v06/identity_tls.py init` once. The existing `~/.adega-lan-tls` is untouched. Keep the new directory `~/.adega-identity-tls` private. Do not regenerate on network change.
2. Keep the validated kiosk_server running on loopback. Run `python ~/adega-pilot-v06/identity_tls.py serve --host 10.70.29.213` in another SSH terminal (replace the address when changing network). This binds the specified private address and loopback, not all interfaces. Alternatively use a transient systemd user service. Check `curl --noproxy '*' --cacert ~/.adega-identity-tls/ca.pem --resolve adega.home.arpa:9443:127.0.0.1 https://adega.home.arpa:9443/api/v2/kiosk/health`.
3. Extract Android patch at project root and copy only `~/.adega-identity-tls/ca.pem` into `app/src/debug/res/raw/adega_lan_ca.pem`, replacing the old public CA. Compile debug APK with existing Gradle dependencies. Open Wi-Fi mode, set current address and save; login or restore existing saved session. IP is stored independently of credentials. If changing addresses, sign out first or force-stop app and reopen; the address can be edited on login even with a saved session. If automatic restore fails, edit address then retry. Don't change the identity or certificate. Never share the private key. Use a trusted private network; no router port forwarding.
4. Secure USB/emulator fallback: forward local 9443 and 9444 to Acer loopback through SSH. For USB use `adb -d reverse tcp:9443 tcp:9443` and `adb -d reverse tcp:9444 tcp:9444`, then select Wi-Fi mode and set `127.0.0.1`. For emulator use Wi-Fi mode and `10.0.2.2` with the same Windows SSH forwards. This keeps normal TLS validation and enables social endpoints, unlike the old USB/Emulator HTTP modes. On Wi-Fi direct, use actual Acer IP, not the tunnel endpoints.
5. Validate Owner input and Social, and verify that leaving the kiosk for Maintenance makes `/api/v2/kiosk/health` unavailable (503) and prevents physical input into the personal desktop. Full guest input remains disabled.

## Rollback

Stop gateway, restore the previous Android patch and old public CA if necessary. The previous loopback USB and emulator transports remain available. No database migration or changes to the old TLS directory. Do not enable the old personal desktop backend.

## Verification

10 Python TLS tests passed, including authenticated real WSS to a simulated input engine, distinct loopback addresses with the same verified name, wrong name, IP mismatch, unknown CA and cleartext rejection. 22 Kotlin checks passed for address validation and URL construction. Full Android/OkHttp build and physical network are not verified here. No automatic discovery, permanent services, full guest delegation, or certificate renewal implemented. Certificate valid 365 days. Restart gateway with the new private IP after moving networks, keeping the certificate. No changes made to Acer directly.
