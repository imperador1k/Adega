#!/usr/bin/env bash
# Stages a separate user-owned tree. Keeps the original remote and its environment intact.
set -euo pipefail
umask 077
[[ $(id -un) == imperador1k ]] || { echo 'Executar como imperador1k sem sudo.'; exit 1; }
cd "$(dirname "$0")/.."
unit=adega-remote-web.service
drop="$HOME/.config/systemd/user/$unit.d/90-party-integration.conf"
dest="$HOME/.local/share/adega-party-integration"
python="$HOME/adega-pilot-v06/.venv/bin/python"
state="$HOME/.local/state/adega-after-hours"
verify() {
    (cd "$dest"; sha256sum --quiet -c SHA256SUMS) || return 1
    cmp "$dest/service.conf" "$drop" || return 1
    systemctl --user is-active "$unit" || return 1
    ip=$("$python" -B -c 'from deployment.autonomous import lan_address; print(lan_address() or "")')
    [[ -n "$ip" ]] || return 1
    curl -fsS --noproxy '*' --max-time 6 --resolve "adega-connect.duckdns.org:9445:$ip" \
      https://adega-connect.duckdns.org:9445/api/party/screen | "$python" -B -c 'import json,sys; print("After Hours ·",json.load(sys.stdin)["phase"])'
}
rollback() {
    cmp "$dest/service.conf" "$drop" || return 1
    mv "$drop" "$dest/disabled.conf"
    systemctl --user daemon-reload
    systemctl --user restart "$unit"
    mv "$dest" "$dest.disabled.$(date +%s)"
}
check() {
    previous="$HOME/.local/share/adega-after-hours"
    previous_drop="$HOME/.config/systemd/user/$unit.d/80-after-hours.conf"
    if [[ -e "$previous" || -e "$previous_drop" || -L "$previous" || -L "$previous_drop" ]]; then
        [[ -d "$previous" && ! -L "$previous" && -f "$previous_drop" && ! -L "$previous_drop" ]]
        (cd "$previous"; sha256sum --quiet -c SHA256SUMS)
        cmp "$previous/service.conf" "$previous_drop"
        while read -r f; do
            [[ ! -L "$previous/$f" ]]
            git show "542a06a:$f" | cmp - "$previous/$f"
        done < <(git ls-tree -r --name-only 542a06a -- deployment web_remote afterhours)
    fi
    [[ ! -e "$dest" && ! -L "$dest" && ! -e "$drop" && ! -L "$drop" ]]
    [[ -x "$python" && -z "$(git status --porcelain)" ]]
    cmp "$HOME/.config/systemd/user/$unit" deployment/$unit
    git diff --exit-code 34a732f -- deployment/autonomous.py deployment/web_autonomous.py deployment/$unit
    for f in deployment/{web_autonomous,autonomous,web_remote}.py web_remote/{app.js,index.html,style.css,arch.svg,manifest.webmanifest}; do
        git show "34a732f:$f" | cmp - "$HOME/adega-web-remote/$f"
    done
    "$python" -B -m afterhours.manage validate
    systemctl --user is-active "$unit" || return 1
}
case "${1:-}" in
 diagnose) "$python" -B -m deployment.party_diagnose ;;
 check) check ;;
 install)
    check
    mkdir -p "$state" "$(dirname "$drop")" "$(dirname "$dest")"
    mkdir "$dest"
    # Preserve a failed staging tree for diagnosis without blocking the next attempt.
    trap 'if [[ ! -e "$drop" && -d "$dest" ]]; then mv "$dest" "$dest.failed.$(date +%s)"; fi' EXIT
    git archive HEAD deployment web_remote afterhours | tar -xf - -C "$dest"
    "$python" -m pip install --no-deps --target "$dest/lib" 'wsproto==1.3.2' 'h11==0.16.0'
    (cd "$dest"; PYTHONPATH="$dest/lib" "$python" -B -c 'import afterhours.api, deployment.web_remote')
    cp -p "$HOME/.config/systemd/user/$unit" "$dest/unit.before"
    if [[ -f "$state/party.sqlite3" ]]; then
        "$python" -B - "$state" <<'PYBACKUP'
from pathlib import Path
import sqlite3,sys,time
root=Path(sys.argv[1])
db=sqlite3.connect((root/'party.sqlite3').as_uri()+'?mode=ro',uri=True)
if db.execute("PRAGMA integrity_check").fetchall()!=[('ok',)]:
    raise SystemExit("SQLite inválido.")
if db.execute("SELECT COUNT(*) FROM checkpoint").fetchone()[0]:
    raise SystemExit("Fechar a sala antes de atualizar.")
backup=sqlite3.connect(root/f'backup-{time.time_ns()}.sqlite3')
db.backup(backup)
backup.close()
db.close()
PYBACKUP
    fi
    printf '[Service]\nWorkingDirectory=%s\nEnvironment=ADEGA_AFTER_HOURS=1\nEnvironment=PYTHONPATH=%s/lib\n' "$dest" "$dest" > "$dest/service.conf"
    (cd "$dest"; find deployment web_remote afterhours lib service.conf -type f -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
    install -m 0600 "$dest/service.conf" "$drop"
    systemctl --user daemon-reload || { rollback; exit 1; }
    systemctl --user restart "$unit" || { rollback; exit 1; }
    for i in {1..8}; do
        sleep 2
        if verify; then exit 0; fi
    done
    rollback; exit 1 ;;
 verify) verify ;;
 rollback) rollback ;;
 *) echo 'diagnose | check | install | verify | rollback'; exit 2 ;;
esac
