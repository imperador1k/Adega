#!/usr/bin/env bash
# Run as imperador1k, from SSH. Root only installs known files into /opt and /run.
set -euo pipefail
src="$(cd -- "$(dirname -- "$0")" && pwd)"
base=/opt/adega-kiosk-pilot
core="$HOME/adega-pilot-v06"
runtime=/run/adega-kiosk-bridge
backup="$base/launcher.py.v095.bak"
[[ $(id -un) == imperador1k ]] || { echo 'Run as imperador1k, without sudo.' >&2; exit 1; }
id adega-kiosk >/dev/null
[[ -f "$core/backend/core_v2/server.py" && -x "$core/.venv/bin/python" && -f "$HOME/.adega-pilot/identity.sqlite3" ]] || { echo 'Existing core/database not found.' >&2; exit 1; }
[[ -f "$base/launcher.py" && -f "$base/app_windows.py" ]] || { echo 'Existing kiosk launcher missing.' >&2; exit 1; }
sudo -v
if sudo -u adega-kiosk test -x "$HOME"; then
  echo 'Owner home accessible to kiosk; run v0.9.5 protection check first.' >&2; exit 1
fi
sudo -u adega-kiosk test -x "$base/firefox-restricted/firefox" || { echo 'Restricted browser unavailable.' >&2; exit 1; }
"$core/.venv/bin/python" -c 'import flask; from websockets.sync.server import serve'
for unit in adega-secure-lan.service adega-core.service adega-pilot-v06.service adega-pilot.service adega-lan-tls.service adega-remote.service adega-kiosk-core.service; do
  if ! state=$(systemctl --user show -p LoadState --value "$unit"); then
    [[ "$state" == not-found ]] || { echo "Cannot query $unit" >&2; exit 1; }
  fi
  if [[ "$state" != not-found ]]; then systemctl --user stop "$unit"; fi
done
# Preserve the old launcher and XFCE autostart rather than overwriting them.
if ! sudo test -e "$backup"; then sudo cp -a -- "$base/launcher.py" "$backup"; fi
if [[ -f "$HOME/.config/autostart/adega-v08.desktop" ]]; then
  [[ ! -e "$HOME/.config/autostart/adega-v08.desktop.v095.bak" ]] || { echo 'Autostart backup exists; inspect first.' >&2; exit 1; }
  mv -- "$HOME/.config/autostart/adega-v08.desktop" "$HOME/.config/autostart/adega-v08.desktop.v095.bak"
fi
sudo install -d -m 0755 -o root -g root "$base/backend/core_v2"
for f in __init__.py identity.py remote.py linux_adapter.py kiosk_bridge.py; do
  sudo install -m 0644 -o root -g root "$src/backend/core_v2/$f" "$base/backend/core_v2/$f"
done
sudo install -m 0644 -o root -g root "$src/deployment/kiosk/kiosk_remote.py" "$base/kiosk_remote.py"
if sudo test -L "$runtime"; then echo 'Unsafe runtime path.' >&2; exit 1; fi
sudo install -d -m 2750 -o adega-kiosk -g "$(id -gn)" "$runtime"
install -m 0644 "$src/backend/core_v2/kiosk_bridge.py" "$src/backend/core_v2/kiosk_server.py" "$core/backend/core_v2/"
sudo install -m 0644 -o root -g root "$src/deployment/kiosk/launcher.py" "$base/launcher.py"
echo 'Bridge installed. Close open apps and press Alt+F4 in ADEGA to reload.'
echo 'No LightDM, TLS, DRM, database or Android changes. /run directory is temporary.'
