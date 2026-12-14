#!/usr/bin/env bash
set -eu
if [[ $(id -un) != imperador1k ]]; then echo 'Run as imperador1k (not sudo).'; exit 1; fi
for app in lightdm xfwm4 python; do command -v "$app"; done
systemctl is-active lightdm.service
/usr/bin/python -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk; print('GTK3 OK')"
if getent passwd adega-kiosk >/dev/null; then echo 'Account already exists; stop and inspect before proceeding.'; exit 1; fi
for p in /opt/adega-kiosk-pilot /usr/share/xsessions/adega-kiosk.desktop; do
  if [[ -e "$p" || -L "$p" ]]; then echo "Already exists: $p"; exit 1; fi
done
printf '\nOwner home permissions:\n'; stat -c '%a %U %n' "$HOME"
printf '\nApplications (missing ones can be addressed later):\n'
for app in firefox flatpak kodi steam lutris retroarch vlc; do command -v "$app" || echo "Missing: $app"; done
if command -v flatpak >/dev/null; then flatpak list --system --app || true; fi
printf '\nRead-only preflight completed. No configuration changed.\n'
