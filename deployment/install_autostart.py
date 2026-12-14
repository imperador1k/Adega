#!/usr/bin/env python3
"""Install the existing ADEGA v0.6 core + v0.7 TLS as XFCE user services.
No database, certificate, app source or legacy service code is modified.
Run as the normal graphical-session user (never sudo).
"""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import subprocess
import sys

HOME = Path.home()
BASE = HOME / 'adega-pilot-v06'
DB = HOME / '.adega-pilot/identity.sqlite3'
TLS = HOME / '.adega-lan-tls'
UNITS = HOME / '.config/systemd/user'
AUTO = HOME / '.config/autostart'
STATE = HOME / '.local/state/adega-autostart-v08'
LEGACY = AUTO / 'adega-remote.desktop'
CORE = UNITS / 'adega-core.service'
LAN = UNITS / 'adega-secure-lan.service'
DESKTOP = AUTO / 'adega-v08.desktop'
START = STATE / 'start-session.sh'
MANAGED = (CORE, LAN, DESKTOP)
OLD_UNITS = ('adega-remote.service', 'adega-pilot.service', 'adega-pilot-v06.service', 'adega-lan-tls.service')


def ctl(*args, check=True):
    return subprocess.run(['systemctl', '--user', *args], check=check, text=True, capture_output=True)


def stop_if_loaded(unit):
    p = ctl('show', '-p', 'LoadState', '--value', unit, check=False)
    if p.stdout.strip() not in ('not-found', ''):
        ctl('stop', unit)
    elif p.returncode and p.stdout.strip() != 'not-found':
        raise RuntimeError(f'Cannot query {unit}: {p.stderr.strip()}')


def host_value():
    host = ipaddress.IPv4Address(json.loads((TLS / 'host.json').read_text())['host'])
    if not any(host in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        raise ValueError('Certificate IP must be a private IPv4 address.')
    return str(host)


def preflight():
    if sys.platform != 'linux' or os.geteuid() == 0:
        raise RuntimeError('Run on the Acer as your normal user, without sudo.')
    for path in (BASE/'backend/core_v2/server.py', BASE/'lan_tls.py', BASE/'.venv/bin/python', DB, TLS/'host.json', TLS/'server.pem', TLS/'server.key', TLS/'ca.pem'):
        if not path.is_file():
            raise RuntimeError(f'Missing {path}; complete v0.7 first.')
    host = host_value()
    result = subprocess.run(['/usr/bin/ip', '-j', '-4', 'addr', 'show'], check=True, text=True, capture_output=True)
    if not any(a.get('local') == host for i in json.loads(result.stdout) for a in i.get('addr_info', [])):
        raise RuntimeError(f'The certificate IP {host} is not assigned to this Acer. Do not regenerate the certificate blindly.')
    env = ctl('show-environment').stdout
    if not any(line.startswith('DISPLAY=') and line.split('=', 1)[1] for line in env.splitlines()):
        raise RuntimeError('No DISPLAY in the user service manager. Log in to XFCE first.')
    subprocess.run([str(BASE/'.venv/bin/python'), '-c', 'import flask, websockets; from websockets.sync.server import serve'], check=True)
    return host


def render(host):
    core = '''[Unit]
Description=ADEGA Core v0.6 (private loopback)
PartOf=graphical-session.target
StartLimitIntervalSec=0

[Service]
Type=simple
WorkingDirectory=%h/adega-pilot-v06
ExecStart=%h/adega-pilot-v06/.venv/bin/python -m backend.core_v2.server serve --linux-pilot --websocket --db %h/.adega-pilot/identity.sqlite3
Restart=always
RestartSec=5
UMask=0077
'''
    lan = f'''[Unit]
Description=ADEGA TLS gateway v0.7
Wants=adega-core.service
After=adega-core.service
PartOf=adega-core.service graphical-session.target
StartLimitIntervalSec=0

[Service]
Type=simple
ExecStart=/usr/bin/python %h/adega-pilot-v06/lan_tls.py serve --host {host}
Restart=always
RestartSec=5
UMask=0077
'''
    desktop = f'''[Desktop Entry]
Type=Application
Name=ADEGA secure remote
Exec="{START}"
Terminal=false
StartupNotify=false
OnlyShowIn=XFCE;
'''
    start = '''#!/usr/bin/env bash
set -euo pipefail
systemctl --user import-environment DISPLAY
if [[ -n ${XAUTHORITY:-} ]]; then
    systemctl --user import-environment XAUTHORITY
else
    systemctl --user unset-environment XAUTHORITY
fi
if [[ -n ${DBUS_SESSION_BUS_ADDRESS:-} ]]; then
    systemctl --user import-environment DBUS_SESSION_BUS_ADDRESS
fi
exec systemctl --user restart adega-core.service adega-secure-lan.service
'''
    return core, lan, desktop, start


def install():
    host = preflight()
    if STATE.exists() or any(p.exists() or p.is_symlink() for p in MANAGED):
        raise RuntimeError('Install state or managed files already exist. Refusing overwrite. Use status or rollback.')
    if LEGACY.is_symlink():
        raise RuntimeError('Legacy autostart is a symlink; refusing automatic replacement.')
    for d in (UNITS, AUTO): d.mkdir(parents=True, exist_ok=True)
    STATE.mkdir(parents=True, mode=0o700)
    if LEGACY.exists():
        (STATE/'legacy.desktop').write_bytes(LEGACY.read_bytes())
    # Record original state before modifying autostart; rollback is available on error.
    (STATE/'installed.json').write_text(json.dumps({'host':host, 'had_legacy':LEGACY.exists()}))
    core, lan, desktop, start = render(host)
    for p, content in zip((*MANAGED,START), (core,lan,desktop,start)):
        p.write_text(content, encoding='utf-8')
    START.chmod(0o700)
    LEGACY.write_text('[Desktop Entry]\nType=Application\nName=ADEGA legacy remote (disabled)\nHidden=true\n', encoding='utf-8')
    ctl('daemon-reload')
    # Do not let the old PIN API and the new access-control API run together.
    for unit in OLD_UNITS: stop_if_loaded(unit)
    ctl('start', 'adega-core.service', 'adega-secure-lan.service')
    print('Services requested. Verify status and HTTPS before rebooting.')
    print('The services start again when XFCE logs in. No root/linger changes made.')


def rollback():
    marker = STATE/'installed.json'
    if not marker.is_file():
        raise RuntimeError('No installation marker; refusing to remove unknown files.')
    saved = json.loads(marker.read_text())
    if saved['had_legacy'] and not (STATE/'legacy.desktop').is_file():
        raise RuntimeError('Legacy backup missing; refusing rollback.')
    for unit in ('adega-secure-lan.service', 'adega-core.service'): stop_if_loaded(unit)
    for p in (*MANAGED,START): p.unlink(missing_ok=True)
    if saved['had_legacy']: LEGACY.write_bytes((STATE/'legacy.desktop').read_bytes())
    else: LEGACY.unlink(missing_ok=True)
    ctl('daemon-reload')
    for p in (STATE/'legacy.desktop', marker): p.unlink(missing_ok=True)
    STATE.rmdir()
    print('Original autostart restored. No remote service started automatically by rollback.')
    print('WARNING: the original PIN remote may start at next XFCE login. Stop it before running v0.7 manually.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['check','install','status','rollback'])
    args=p.parse_args()
    try:
        if args.command=='check': print('Preflight OK. Certificate IP:', preflight())
        elif args.command=='install': install()
        elif args.command=='rollback': rollback()
        else:
            result=ctl('status','adega-core.service','adega-secure-lan.service','--no-pager',check=False)
            print(result.stdout); print(result.stderr, file=sys.stderr); return result.returncode
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as e:
        print('ERROR:',e, file=sys.stderr)
        if isinstance(e,subprocess.CalledProcessError) and e.stderr: print(e.stderr,file=sys.stderr)
        if (STATE/'installed.json').exists(): print('Installation marker exists. Review status or use rollback.',file=sys.stderr)
        return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
