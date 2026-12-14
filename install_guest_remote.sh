#!/usr/bin/env bash
# Run from the extracted patch as imperador1k, without sudo.
set -euo pipefail
umask 077
src=$(cd -- "$(dirname -- "$0")" && pwd)
base="$HOME/adega-pilot-v06"
dest="$base/backend/core_v2"
db="$HOME/.adega-pilot/identity.sqlite3"
state="$HOME/.local/state/adega-guest-remote-v099"
core=adega-kiosk-core.service
tls=adega-kiosk-tls.service
files=(control.py remote.py social.py ws_input.py server.py kiosk_server.py)
[[ $(id -un) == imperador1k ]] || { echo 'Run as imperador1k, without sudo.' >&2; exit 1; }
[[ -f "$db" && -x "$base/.venv/bin/python" && -f "$base/autonomous.py" ]] || { echo 'Install v0.9.8 first.' >&2; exit 1; }
for unit in "$core" "$tls"; do
  [[ $(systemctl --user show -p LoadState --value "$unit") == loaded ]] || { echo "Missing $unit" >&2; exit 1; }
done
case "${1:-install}" in
  status)
    systemctl --user status "$core" "$tls" --no-pager || true
    curl --fail --silent --show-error http://127.0.0.1:8766/api/v2/health; echo
    exit 0;;
  rollback)
    [[ -f "$state/ready" ]] || { echo 'No completed backup; inspect before rollback.' >&2; exit 1; }
    systemctl --user stop "$tls" "$core"
    for f in "${files[@]}"; do install -m 0600 "$state/$f" "$dest/$f"; done
    # Restore code only; preserve newer accounts/social activity, and clear the new grants.
    "$base/.venv/bin/python" - "$db" <<'PY'
import sqlite3,sys
with sqlite3.connect(sys.argv[1]) as db:
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='guest_remote_grants'").fetchone():
        db.execute('DELETE FROM guest_remote_grants')
PY
    systemctl --user start "$core" "$tls"
    mv "$state" "$state.rolled-back-$(date +%Y%m%d%H%M%S)"
    echo 'Prior backend restored; new guest grants cleared.'; exit 0;;
  install) ;;
  *) echo 'Usage: install_guest_remote.sh [install|status|rollback]' >&2; exit 2;;
esac
[[ ! -e "$state" && ! -L "$state" ]] || { echo 'Backup exists; use status or rollback.' >&2; exit 1; }
for f in "${files[@]}"; do [[ -f "$src/backend/core_v2/$f" && -f "$dest/$f" ]] || { echo "Missing $f" >&2; exit 1; }; done
"$base/.venv/bin/python" - "$src" <<'PY'
import pathlib,sys
for f in (pathlib.Path(sys.argv[1])/'backend/core_v2').glob('*.py'):
    compile(f.read_text(),str(f),'exec')
import flask
from websockets.sync.server import serve
PY
# Backup before changing anything. sqlite backup API produces a consistent copy.
mkdir -p "$state"
chmod 0700 "$state"
for f in "${files[@]}"; do cp -p "$dest/$f" "$state/$f"; done
"$base/.venv/bin/python" - "$db" "$state/identity-before.sqlite3" <<'PY'
import sqlite3,sys
from contextlib import closing
with closing(sqlite3.connect(sys.argv[1])) as src, closing(sqlite3.connect(sys.argv[2])) as dst:
    src.backup(dst)
PY
touch "$state/ready"
systemctl --user stop "$tls" "$core"
for f in "${files[@]}"; do install -m 0600 "$src/backend/core_v2/$f" "$dest/$f"; done
systemctl --user start "$core" "$tls"
echo "Installed. Private backup: $state"
echo 'Wait for kiosk health and guest_remote:true; no database reset, TLS or launcher changes.'
