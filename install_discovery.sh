#!/usr/bin/env bash
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
base="$HOME/adega-pilot-v06"
units="$HOME/.config/systemd/user"
unit=adega-discovery.service
[[ $(id -un) == imperador1k ]] || { echo 'Run as imperador1k, without sudo.' >&2; exit 1; }
case "${1:-install}" in
 status) systemctl --user status "$unit" --no-pager || true; exit 0;;
 rollback) systemctl --user disable --now "$unit" || true; rm -f -- "$units/$unit" "$base/discovery.py"; systemctl --user daemon-reload; echo 'ADEGA discovery removed. Avahi system service left unchanged.'; exit 0;;
 install) ;;
 *) echo 'Usage: install_discovery.sh [install|status|rollback]' >&2; exit 2;;
esac
for f in "$base/autonomous.py" "$base/identity_tls.py" "$HOME/.adega-identity-tls/ca.pem" "$base/.venv/bin/python"; do [[ -f "$f" ]] || { echo "Missing $f" >&2; exit 1; }; done
for u in adega-kiosk-core.service adega-kiosk-tls.service; do [[ $(systemctl --user show -p LoadState --value "$u") == loaded ]] || { echo "Missing $u" >&2; exit 1; }; done
[[ -x /usr/bin/avahi-publish-service ]] || { echo 'Install avahi first: sudo pacman -S --needed avahi' >&2; exit 1; }
systemctl is-active --quiet avahi-daemon.service || { echo 'Start Avahi: sudo systemctl enable --now avahi-daemon.service' >&2; exit 1; }
for f in "$base/discovery.py" "$units/$unit"; do [[ ! -e "$f" && ! -L "$f" ]] || { echo "Already exists: $f; use status or rollback" >&2; exit 1; }; done
"$base/.venv/bin/python" - "$src/deployment/discovery.py" <<'PY'
import sys,pathlib
p=pathlib.Path(sys.argv[1]); compile(p.read_text(),str(p),'exec')
PY
mkdir -p "$units"
install -m 0600 "$src/deployment/discovery.py" "$base/discovery.py"
install -m 0644 "$src/deployment/$unit" "$units/$unit"
systemctl --user daemon-reload
systemctl --user enable --now "$unit"
echo 'Discovery enabled. No backend restart or database changes.'
