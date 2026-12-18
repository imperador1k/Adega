#!/usr/bin/env bash
# Incremental overlay over the verified 95-party-final installation.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
[[ $(id -un) == imperador1k && $EUID != 0 ]] || exit 1
unit=adega-remote-web.service
base=66ae3df0a1488e7c168221372b48575b71455a5e
old="$HOME/.local/share/adega-party-final"
libs="$HOME/.local/share/adega-party-integration"
new="$HOME/.local/share/adega-rc8"
dir="$HOME/.config/systemd/user/$unit.d"
drop="$dir/96-adega-rc8.conf"
db="$HOME/.local/state/adega-after-hours/party.sqlite3"
py="$HOME/adega-pilot-v06/.venv/bin/python"
exec 9>"$HOME/.local/share/.adega-rc8.lock"
flock -n 9
[[ -x $py && -d $dir && ! -L $dir && ! -L $old && ! -L $new && ! -L $drop ]]
[[ -z $(git status --porcelain) ]]
cmp "deployment/$unit" "$HOME/.config/systemd/user/$unit"

tree(){
    local root=$1 rev=$2 conf=$3 f
    [[ -d $root && ! -L $conf && -f $conf ]]
    cmp "$root/service.conf" "$conf"
    printf '[Service]\nWorkingDirectory=%s\nEnvironment=ADEGA_AFTER_HOURS=1\nEnvironment=PYTHONPATH=%s/lib\n' "$root" "$libs" | cmp - "$conf"
    diff <(git ls-tree -r --name-only "$rev" -- deployment afterhours web_remote | LC_ALL=C sort) <(cd "$root"; find deployment afterhours web_remote ! -type d ! -path '*/__pycache__/*.pyc' | LC_ALL=C sort)
    (cd "$root"; sha256sum --quiet -c SHA256SUMS)
    git rev-parse --verify "$rev^{commit}" >/dev/null
    while IFS= read -r f; do
        [[ ! -L $root/$f ]]
        git show "$rev:$f" | cmp - "$root/$f"
    done < <(git ls-tree -r --name-only "$rev" -- deployment afterhours web_remote)
}
[[ -d "$libs/lib" && ! -L "$libs" && ! -L "$libs/lib" ]]
(cd "$libs"; sha256sum --quiet -c SHA256SUMS)
tree "$old" "$base" "$dir/95-party-final.conf"
snapshot(){
    [[ ! -L $db ]]
    if [[ -f $db ]]; then
        "$py" -B - "$db" "$1" <<'PY'
from pathlib import Path
import sqlite3,sys
source,target=map(Path,sys.argv[1:])
db=sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)
if db.execute("PRAGMA integrity_check").fetchall()!=[('ok',)]:
    raise SystemExit('SQLite inválido')
if db.execute("SELECT COUNT(*) FROM checkpoint").fetchone()[0]:
    raise SystemExit('Fecha primeiro a sala.')
if str(target)!='check':
    if target.exists(): raise SystemExit('Cópia já existente')
    dest=sqlite3.connect(target)
    db.backup(dest)
    if dest.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:
        raise SystemExit('Backup inválido')
    dest.close()
db.close()
PY
    fi
}
health(){
    local ip
    ip=$("$py" -B -c 'from deployment.autonomous import lan_address; print(lan_address() or "")') || return 1
    [[ -n $ip ]] || return 1
    curl -fsS --noproxy '*' --max-time 5 --resolve "adega-connect.duckdns.org:9445:$ip" \
      https://adega-connect.duckdns.org:9445/api/party/screen |
      "$py" -B -c 'import json,sys; print(json.load(sys.stdin)["phase"])'
}
check(){
    [[ ! -e $drop && ! -e $new ]]
    systemctl --user is-active "$unit"
    [[ $(systemctl --user show -p WorkingDirectory --value "$unit") == "$old" ]]
    [[ $(health) == idle ]]
    snapshot check
    PYTHONPATH="$libs/lib" "$py" -B -c 'import afterhours.api, deployment.web_remote'
    "$py" -B -m afterhours.manage validate
}
activate(){
    systemctl --user daemon-reload || return 1
    systemctl --user restart "$unit" || return 1
    for i in {1..10}; do
        sleep 2
        if [[ $(systemctl --user show -p WorkingDirectory --value "$unit") == "$1" ]] && health; then return 0; fi
    done
    return 1
}
rollback(){
    cmp "$new/service.conf" "$drop"
    mv "$drop" "$new/disabled.conf"
    activate "$old"
    mv "$new" "$new.disabled.$(date +%s)"
}
case ${1:-} in
check) check ;;
install)
    check
    mkdir "$new"
    trap 'if [[ ! -e "$drop" && -d "$new" ]]; then mv "$new" "$new.failed.$(date +%s)"; fi' EXIT
    git archive HEAD deployment web_remote afterhours | tar -xf - -C "$new"
    printf '[Service]\nWorkingDirectory=%s\nEnvironment=ADEGA_AFTER_HOURS=1\nEnvironment=PYTHONPATH=%s/lib\n' "$new" "$libs" > "$new/service.conf"
    cp "$dir/95-party-final.conf" "$new/previous.conf"
    systemctl --user stop "$unit"
    trap 'systemctl --user start "$unit"' ERR
    snapshot "$new/before.sqlite3"
    (cd "$new"; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
    tree "$new" HEAD "$new/service.conf"
    install -m 0600 "$new/service.conf" "$drop"
    trap - ERR
    if ! activate "$new"; then rollback; exit 1; fi ;;
verify)
    tree "$new" HEAD "$drop"
    [[ $(systemctl --user show -p WorkingDirectory --value "$unit") == "$new" ]]
    health ;;
rollback)
    tree "$new" HEAD "$drop"
    snapshot check
    rollback ;;
*) echo 'check | install | verify | rollback'; exit 2 ;;
esac
