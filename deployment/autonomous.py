#!/usr/bin/env python3
"""ADEGA service supervisor. No desktop access, credentials or certificate creation."""
import argparse
import ipaddress
import json
import os
import pwd
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

BASE = Path.home() / 'adega-pilot-v06'
SOCKET = Path('/run/adega-kiosk-bridge/input.sock')
PRIVATE = tuple(ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))


def select_address(routes, interfaces):
    """Use only the primary IPv4 default route; never bind a wildcard/public IP."""
    candidates = [r for r in routes if r.get('dev') and r.get('type','unicast') == 'unicast']
    if not candidates:
        return None
    metric = min(r.get('metric', 0) for r in candidates)
    best = [r for r in candidates if r.get('metric', 0) == metric]
    devices = {r['dev'] for r in best}
    if len(devices) != 1:
        return None
    dev = devices.pop()
    valid = set()
    for interface in interfaces:
        if interface.get('ifname') != dev:
            continue
        for address in interface.get('addr_info', []):
            if address.get('family') != 'inet' or address.get('scope') != 'global':
                continue
            if any(address.get(k) for k in ('tentative','dadfailed','deprecated')):
                continue
            try:
                ip = ipaddress.IPv4Address(address['local'])
            except (KeyError, ValueError):
                continue
            if any(ip in net for net in PRIVATE):
                valid.add(str(ip))
    sources = {r['prefsrc'] for r in best if r.get('prefsrc')}
    if sources:
        return next(iter(sources)) if len(sources) == 1 and sources <= valid else None
    return next(iter(valid)) if len(valid) == 1 else None


def read_json(*args):
    return json.loads(subprocess.check_output(['ip','-j','-4',*args], text=True, timeout=3))


def lan_address():
    try:
        return select_address(read_json('route','show','default'), read_json('addr','show'))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def properties(text):
    return dict(line.split('=',1) for line in text.splitlines() if '=' in line)


def active_kiosk(sessions):
    matches = [sid for sid, info in sessions if info.get('Name') == 'adega-kiosk'
               and info.get('Seat') == 'seat0' and info.get('Type') == 'x11'
               and info.get('Remote') == 'no' and info.get('Active') == 'yes']
    return matches[0] if len(matches) == 1 else None


def kiosk_session():
    try:
        ids = subprocess.check_output(['loginctl','show-user','adega-kiosk','-p','Sessions','--value'], text=True, timeout=3).split()
        sessions = []
        for sid in ids:
            raw = subprocess.check_output(['loginctl','show-session',sid,'-p','Name','-p','Seat','-p','Type','-p','Remote','-p','Active'], text=True, timeout=3)
            sessions.append((sid, properties(raw)))
        return active_kiosk(sessions)
    except (OSError, subprocess.SubprocessError):
        return None


def bridge_identity():
    try:
        info = SOCKET.lstat()
        if stat.S_ISSOCK(info.st_mode) and info.st_uid == pwd.getpwnam('adega-kiosk').pw_uid:
            session = kiosk_session()
            if session:
                return (session, info.st_dev, info.st_ino)
    except (OSError, KeyError):
        pass
    return None


def child_command(mode, key):
    if mode == 'core':
        return [str(BASE/'.venv/bin/python'),'-m','backend.core_v2.kiosk_server','--db',str(Path.home()/'.adega-pilot/identity.sqlite3')]
    return [sys.executable,str(BASE/'identity_tls.py'),'serve','--host',key]


def stop_child(child):
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=3)


def supervise(mode):
    key_fn = bridge_identity if mode == 'core' else lan_address
    interval = 1 if mode == 'core' else 3
    stopped = False
    def stop(*_):
        nonlocal stopped
        stopped = True
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    key = None
    print('Waiting for active ADEGA kiosk' if mode == 'core' else 'Waiting for private IPv4 on primary interface',flush=True)
    while not stopped:
        key = key_fn()
        if key is not None:
            break
        time.sleep(interval)
    if stopped:
        return 0
    print(f'Starting {mode}: {key}',flush=True)
    with subprocess.Popen(child_command(mode,key),cwd=BASE) as child:
        try:
            while not stopped:
                if child.poll() is not None:
                    print(f'{mode} exited: {child.returncode}',flush=True)
                    return 1
                if key_fn() != key:
                    print(f'{mode}: session/socket or network changed; restarting',flush=True)
                    return 0
                time.sleep(interval)
            return 0
        finally:
            stop_child(child)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['core','tls','check'])
    args=parser.parse_args()
    if os.getuid() != pwd.getpwnam('imperador1k').pw_uid or os.getuid() == 0:
        parser.error('Run as imperador1k, not root.')
    if args.mode == 'check':
        session, address = bridge_identity(), lan_address()
        print('Kiosk session/socket:',session or 'NOT READY')
        print('Primary private IPv4:',address or 'NOT READY')
        return 0 if session and address else 1
    return supervise(args.mode)

if __name__ == '__main__':
    raise SystemExit(main())
