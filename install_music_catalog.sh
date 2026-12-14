#!/usr/bin/env bash
set -euo pipefail
umask 077
src=$(cd -- "$(dirname -- "$0")" && pwd)
base="$HOME/adega-pilot-v06"
dest="$base/backend/core_v2"
py="$base/.venv/bin/python"
backup="$HOME/.local/state/adega-music-v0102"
core=adega-kiosk-core.service
tls=adega-kiosk-tls.service
[[ $(id -un) == imperador1k && -x "$py" && -f "$dest/server.py" ]] || { echo 'Run as imperador1k on the existing ADEGA installation.' >&2; exit 1; }
case "${1:-stage}" in
 stage)
   [[ ! -e "$dest/music_catalog.py" ]] || cmp "$src/backend/core_v2/music_catalog.py" "$dest/music_catalog.py"
   install -m 0600 "$src/backend/core_v2/music_catalog.py" "$dest/music_catalog.py"
   echo 'MusicBrainz module staged. Existing services unchanged.';;
 activate)
   [[ -f "$dest/music_catalog.py" && ! -e "$backup" ]] || { echo 'Stage first; existing backup must be resolved.' >&2; exit 1; }
   hash=$(sha256sum "$dest/server.py" | cut -d' ' -f1)
   case "$hash" in a92e5406ff4d3177ce1727ee5d55821bd4feb8e200d9096b6e3a8ba677025ae0|9ed914779a1482d750010a0c1ecc31941bd4dea4cde81fc69030fd9552972f70) ;; *) echo 'Unexpected server.py version; refusing overwrite.' >&2; exit 1;; esac
   cmp "$src/backend/core_v2/music_catalog.py" "$dest/music_catalog.py"
   cd "$base"
   "$py" - "$src/backend/core_v2/server.py" <<'PY'
import sys
from pathlib import Path
import flask
from backend.core_v2.music_catalog import MusicCatalog
compile(Path(sys.argv[1]).read_text(),sys.argv[1],'exec')
PY
   mkdir -p "$backup"; chmod 0700 "$backup"; cp -p "$dest/server.py" "$backup/server.py"
   systemctl --user stop "$tls" "$core"
   install -m 0600 "$src/backend/core_v2/server.py" "$dest/server.py"
   if ! systemctl --user start "$core" "$tls"; then
     install -m 0600 "$backup/server.py" "$dest/server.py"
     systemctl --user restart "$core" "$tls"
     echo 'Start failed; previous server restored.' >&2; exit 1
   fi
   echo 'MusicBrainz endpoint installed. No DB change.';;
 rollback)
   [[ -f "$backup/server.py" ]] || { echo 'No backup.' >&2; exit 1; }
   systemctl --user stop "$tls" "$core"
   install -m 0600 "$backup/server.py" "$dest/server.py"
   systemctl --user start "$core" "$tls"
   mv "$backup" "$backup.rolled-back-$(date +%Y%m%d%H%M%S)";;
 status)
   systemctl --user status "$core" "$tls" --no-pager || true
   curl -fsS http://127.0.0.1:8766/api/v2/health; echo;;
 *) echo 'Usage: install_music_catalog.sh [stage|activate|status|rollback]' >&2; exit 2;;
esac
