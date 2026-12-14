# ADEGA v0.9.6 — Kiosk bridge pilot

The owner-side Core keeps the existing database and authenticates/authorizes REST and WebSocket input. It never uses the owner's X11 display; the launcher process in adega-kiosk executes validated operations over a Unix socket with Linux peer-UID checks. App launch and Home use the launcher's existing application manager, not the old LinuxAdapter app paths. TLS/DRM and Android are unchanged. Only the normal Owner/Admin input leases and existing limited guest permissions are supported. This does not make the kiosk an adversarial security sandbox.

## Install and test

1. Extract the patch on Acer into a new directory (e.g. `~/adega-v096-patch`). Run `bash ~/adega-v096-patch/install_bridge.sh` as imperador1k from SSH, never `sudo bash`. The script stops old remote services and moves the previous XFCE remote autostart aside, preserves the launcher, and installs the new files. It does not configure automatic login.
2. Close apps and Alt+F4 on the kiosk launcher. Supervisor restarts it. Verify `ls -l /run/adega-kiosk-bridge/input.sock`. The socket is owned by adega-kiosk, with owner user's primary group and 0660 permissions. Its parent is 2750. The socket is absent while signed out.
3. Run `cd ~/adega-pilot-v06` then `.venv/bin/python -m backend.core_v2.kiosk_server --db "$HOME/.adega-pilot/identity.sqlite3"` as imperador1k. Keep the SSH terminal open. Never run old graphical backend simultaneously. In another SSH terminal verify `curl http://127.0.0.1:8766/api/v2/kiosk/health` returns `{"bridge":true,"status":"ok","target":"adega-kiosk"}`. The regular health remains 0.6-dev for compatibility with existing APK.
4. From Windows create an SSH tunnel to current Acer IP for loopback 8766 and 8767. Select Emulator in the current APK (USB mode uses adb reverse for both ports). Keep existing certificate and Wi-Fi config unchanged. Login as Owner/Admin, test pointer, keyboard, audio, app launch and Home. The USB/Emulator modes do not allow Social or persistent device login.
5. Release command; use Maintenance locally and confirm the bridge health returns HTTP 503 or connection failure. Re-enter kiosk manually; confirm bridge health and retest. Never enter Linux passwords through the remote keyboard. Stop the pilot with Ctrl+C.

After reboot, recreate `/run/adega-kiosk-bridge` using `sudo install -d -m 2750 -o adega-kiosk -g "$(id -gn)" /run/adega-kiosk-bridge`, then restart the kiosk launcher. No auto-start or IP discovery in this release. The core remains loopback-only; do not expose its plain ports to LAN. The existing Wi-Fi certificate is tied to the home IP and must not be bypassed.

## Rollback

Stop pilot (Ctrl+C), restore `sudo install -m 0644 /opt/adega-kiosk-pilot/launcher.py.v095.bak /opt/adega-kiosk-pilot/launcher.py` and restart the launcher. New bridge modules are inert when the old launcher is running. Leave old XFCE autostart disabled unless intentionally returning to the former personal-desktop control model. The personal account and existing credentials remain untouched. If returning to the old model, only start its services while explicitly using that account's session and without guests.

## Tests

50 tests passed (33 existing kiosk tests + 17 new bridge tests). Tests use Unix sockets, mock X11/GTK, and cover wrong peer IDs, closed bridge, protocol validation, launch and return, rejection of simultaneous apps and maintenance. Additional separate process test with two distinct unprivileged Linux UIDs verified the 2750/0660 group permissions and rejection of the wrong client UID. No Flask installation in test runtime, no Android build or physical X11/LightDM test. Installer syntax checked, not executed against actual Acer. Guest full input, TLS identity migration, boot services and stronger application isolation remain pending.
