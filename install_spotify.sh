#!/usr/bin/env bash
set -euo pipefail
umask 077
src=$(cd -- "$(dirname -- "$0")" && pwd)
base="$HOME/adega-pilot-v06"
dest="$base/backend/core_v2"
py="$base/.venv/bin/python"
backup="$HOME/.local/state/adega-spotify-v0101"
core=adega-kiosk-core.service
tls=adega-kiosk-tls.service
[[ $(id -un) == imperador1k && -x "$py" && -f "$dest/server.py" ]] || { echo 'Run as imperador1k on the existing ADEGA installation.' >&2; exit 1; }
case "${1:-stage}" in
  stage)
    [[ ! -e "$dest/spotify_catalog.py" ]] || { cmp "$src/backend/core_v2/spotify_catalog.py" "$dest/spotify_catalog.py" || { echo 'Existing different module; refusing overwrite.'; exit 1; }; }
    install -m 0600 "$src/backend/core_v2/spotify_catalog.py" "$dest/spotify_catalog.py"
    echo 'Catalog module staged. Existing services unchanged.';;
  activate)
    [[ -f "$dest/spotify_catalog.py" && -f "$HOME/.adega-pilot/spotify.json" ]] || { echo 'Stage and configure first.' >&2; exit 1; }
    [[ ! -e "$backup" ]] || { echo 'Backup exists; inspect or rollback first.' >&2; exit 1; }
    [[ $(sha256sum "$dest/server.py" | cut -d' ' -f1) == "a92e5406ff4d3177ce1727ee5d55821bd4feb8e200d9096b6e3a8ba677025ae0" ]] || { echo 'Unexpected server.py version; refusing overwrite.' >&2; exit 1; }
    "$py" - "$src/backend/core_v2/server.py" <<'PY'
import sys
from pathlib import Path
compile(Path(sys.argv[1]).read_text(),sys.argv[1],'exec')
import flask
PY
    mkdir -p "$backup"; chmod 0700 "$backup"
    cp -p "$dest/server.py" "$backup/server.py"
    systemctl --user stop "$tls" "$core"
    install -m 0600 "$src/backend/core_v2/server.py" "$dest/server.py"
    systemctl --user start "$core" "$tls"
    echo 'Owner catalog endpoint installed. No DB change.';;
  rollback)
    [[ -f "$backup/server.py" ]] || { echo 'No backup.' >&2; exit 1; }
    systemctl --user stop "$tls" "$core"
    install -m 0600 "$backup/server.py" "$dest/server.py"
    systemctl --user start "$core" "$tls"
    mv "$backup" "$backup.rolled-back-$(date +%Y%m%d%H%M%S)"
    echo 'Previous backend restored. Private Spotify configuration retained.';;
  *) echo 'Usage: install_spotify.sh [stage|activate|rollback]' >&2; exit 2;;
esac
