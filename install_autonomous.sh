#!/usr/bin/env bash
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
base="$HOME/adega-pilot-v06"
units="$HOME/.config/systemd/user"
state="$HOME/.local/state/adega-autonomous-v098"
core=adega-kiosk-core.service
tls=adega-kiosk-tls.service
tmp=/etc/tmpfiles.d/adega-kiosk-bridge.conf
[[ $(id -un) == imperador1k ]] || { echo 'Run as imperador1k, without sudo.' >&2; exit 1; }
case "${1:-install}" in
  status)
    systemctl --user status "$core" "$tls" --no-pager || true
    "$base/.venv/bin/python" "$base/autonomous.py" check || true
    exit 0;;
  rollback)
    [[ -f "$state/installed" ]] || { echo 'No install marker; refusing rollback.'; exit 1; }
    systemctl --user disable --now "$tls" "$core" || true
    rm -f -- "$units/$core" "$units/$tls" "$base/autonomous.py"
    sudo rm -f -- "$tmp"
    systemctl --user daemon-reload
    if [[ $(cat "$state/linger-before") == no ]]; then sudo loginctl disable-linger imperador1k; fi
    rm -f -- "$state/installed" "$state/linger-before"
    rmdir "$state"
    echo 'Manual v0.9.7 services can be started again. Old XFCE remote stays disabled.'
    exit 0;;
  install) ;;
  *) echo 'Usage: install_autonomous.sh [install|status|rollback]' >&2; exit 2;;
esac
for file in "$base/backend/core_v2/kiosk_server.py" "$base/identity_tls.py" "$base/.venv/bin/python" "$HOME/.adega-pilot/identity.sqlite3" "$HOME/.adega-identity-tls/ca.pem" "$HOME/.adega-identity-tls/server.pem" "$HOME/.adega-identity-tls/server.key" "$HOME/.adega-identity-tls/host.json"; do
  [[ -f "$file" ]] || { echo "Missing $file" >&2; exit 1; }
done
id adega-kiosk >/dev/null
for path in "$state" "$units/$core" "$units/$tls" "$base/autonomous.py" "$tmp"; do
  [[ ! -e "$path" && ! -L "$path" ]] || { echo "Already exists: $path; use status/rollback or inspect." >&2; exit 1; }
done
sudo -v
if sudo -u adega-kiosk test -x "$HOME"; then echo 'Owner home accessible to kiosk; aborting.' >&2; exit 1; fi
if sudo test -L /run/adega-kiosk-bridge; then echo 'Unsafe runtime path.' >&2; exit 1; fi
"$base/.venv/bin/python" -c 'import flask; from websockets.sync.server import serve'
"$base/.venv/bin/python" "$src/deployment/autonomous.py" check
# Disable obsolete services, never start them again from this installer.
for unit in adega-core.service adega-secure-lan.service adega-remote.service adega-lan-tls.service adega-pilot.service adega-pilot-v06.service; do
  load=$(systemctl --user show -p LoadState --value "$unit" || true)
  if [[ "$load" == loaded ]]; then
    systemctl --user stop "$unit"
    enabled=$(systemctl --user is-enabled "$unit" 2>/dev/null || true)
    case "$enabled" in enabled|enabled-runtime|linked|linked-runtime) systemctl --user disable "$unit";; esac
  fi
done
listeners=$(ss -H -ltn '( sport = :8766 or sport = :8767 or sport = :9443 or sport = :9444 )')
if [[ -n "$listeners" ]]; then
  printf '%s\n' "$listeners" 'Stop the manual core and TLS processes with Ctrl+C, then retry.' >&2
  exit 1
fi
# Retain the former autostart as a backup if somehow re-enabled.
for desktop in "$HOME/.config/autostart/adega-v08.desktop"; do
  if [[ -e "$desktop" || -L "$desktop" ]]; then
    [[ ! -e "$desktop.v098.disabled" && ! -L "$desktop.v098.disabled" ]] || exit 1
    mv -- "$desktop" "$desktop.v098.disabled"
  fi
done
mkdir -p -- "$units"
install -d -m 0700 -- "$state"
loginctl show-user imperador1k -p Linger --value > "$state/linger-before"
touch "$state/installed"
install -m 0700 -- "$src/deployment/autonomous.py" "$base/autonomous.py"
install -m 0644 -- "$src/deployment/$core" "$src/deployment/$tls" "$units/"
# tmpfiles restores the existing bridge directory after reboot; no DB or keys copied.
printf 'd /run/adega-kiosk-bridge 2750 adega-kiosk %s -\n' "$(id -gn)" | sudo tee "$tmp" >/dev/null
sudo systemd-tmpfiles --create "$tmp"
sudo loginctl enable-linger imperador1k
systemctl --user daemon-reload
systemctl --user enable --now "$core" "$tls"
echo 'Services enabled. Check health below; active supervisors alone do not prove readiness.'
