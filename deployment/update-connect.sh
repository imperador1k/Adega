#!/usr/bin/env bash
# Only the user service is restarted. The gateway, key material and database stay untouched.
set -euo pipefail
[[ "$(id -un)" == imperador1k ]] || { echo 'Executar como imperador1k, sem sudo.'; exit 1; }
base="$HOME/adega-pilot-v06"
src="$(cd "$(dirname "$0")" && pwd)/discovery.py"
file="$base/discovery.py"
backup="$base/discovery.py.before-connect"
unit=adega-discovery.service
old=8e1488076edb87b32b857610b310c1e3049b9095e153914e4fd185f0a2c65dbb
new=7f02d7b284d633f0dcb05a1347ed7eabf466cf224fea0bd86ba0fb3832a67564
verify() {
    [[ -f "$1" && ! -L "$1" && -O "$1" ]] && echo "$2  $1" | sha256sum -c - || { echo "Verificação falhou em $1"; exit 1; }
}
swap() {
    local tmp
    tmp=$(mktemp "$base/.connect.XXXXXX")
    install -m 0600 "$1" "$tmp"
    verify "$tmp" "$2"
    mv -T "$tmp" "$file"
    systemctl --user restart "$unit"
}
probe() {
    (cd "$base"; .venv/bin/python -B - <<'PY'
import discovery as d
ip = d.lan_address()
result = d.diagnosis(ip) if ip and d.bridge_identity() else 'no-network-or-kiosk'
print('HTTPS', result)
raise SystemExit(result not in ('ready','ready-pinned'))
PY
    )
    sleep 4
    systemctl --user is-active "$unit"
    avahi-browse -prt _adega._tcp | grep -E '^=;[^;]+;IPv4;ADEGA;_adega\._tcp;.*;9443;'
}
case "${1:-}" in
  check|install)
    verify "$src" "$new"
    verify "$file" "$old"
    [[ ! -e "$backup" && ! -L "$backup" ]] || { echo 'Já existe uma cópia.'; exit 1; }
    if [[ "$1" == install ]]; then
        cp -p -- "$file" "$backup"
        verify "$backup" "$old"
        swap "$src" "$new"
        verify "$file" "$new"
    fi ;;
  verify) verify "$file" "$new"; probe ;;
  rollback)
    verify "$file" "$new"
    verify "$backup" "$old"
    swap "$backup" "$old"
    mv "$backup" "$backup.$(date +%s)" ;;
  *) echo 'check | install | verify | rollback'; exit 2 ;;
esac
