#!/usr/bin/env python3
"""ADEGA kiosk pilot: reversible per-user traversal ACLs, not an OS sandbox."""
import argparse
import os
import pwd
import shutil
import stat
import subprocess
from pathlib import Path

KIOSK = 'adega-kiosk'
OWNER = 'imperador1k'
BASE = Path('/opt/adega-kiosk-pilot')
BACKUP = Path('/var/lib/adega-kiosk-protection/acl.before')
FIREFOX = Path('/usr/lib/firefox')
CHROME = Path('/opt/google/chrome')
RESTRICTED = BASE / 'firefox-restricted/firefox'


def run(args, **kw):
    return subprocess.run(args, check=True, text=True, **kw)


def accessible(user, path):
    return subprocess.run(['runuser', '-u', user, '--', '/usr/bin/test', '-x', str(path)],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def checked_dir(path, uid):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != uid or path.resolve() != path:
        raise RuntimeError(f'Unexpected directory or owner: {path}')
    if uid == 0 and info.st_mode & 0o022:
        raise RuntimeError(f'Writable system directory: {path}')
    return path


def targets():
    if os.geteuid() != 0:
        raise RuntimeError('Run with sudo.')
    for tool in ('getfacl', 'setfacl', 'runuser'):
        if not shutil.which(tool):
            raise RuntimeError(f'Missing {tool}; install Arch package acl if necessary.')
    kiosk, owner = pwd.getpwnam(KIOSK), pwd.getpwnam(OWNER)
    if kiosk.pw_uid == 0 or kiosk.pw_uid == owner.pw_uid:
        raise RuntimeError('Unexpected account identity.')
    if 'wheel' in run(['id', '-Gn', KIOSK], capture_output=True).stdout.split():
        raise RuntimeError('Kiosk user belongs to wheel; inspect before continuing.')
    home = checked_dir(Path(owner.pw_dir), owner.pw_uid)
    paths = [home, checked_dir(FIREFOX, 0), checked_dir(CHROME, 0)]
    checked_dir(BASE, 0)
    if not accessible(KIOSK, RESTRICTED):
        raise RuntimeError('Restricted Firefox is not executable by kiosk user.')
    for p in paths:
        if not accessible(OWNER, p):
            raise RuntimeError(f'Maintenance user lacks access before applying: {p}')
    return paths


def verify(paths):
    for p in paths:
        if accessible(KIOSK, p) or not accessible(OWNER, p):
            raise RuntimeError(f'ACL verification failed: {p}')
    if not accessible(KIOSK, RESTRICTED):
        raise RuntimeError('Restricted Firefox no longer executable.')


def restore():
    checked_dir(BACKUP.parent, 0)
    st = BACKUP.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o077:
        raise RuntimeError('Unsafe backup file.')
    run(['setfacl', '--restore=' + str(BACKUP)])
    BACKUP.unlink()
    print('Previous ACLs restored.')


def apply(paths):
    BACKUP.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    checked_dir(BACKUP.parent, 0)
    if BACKUP.exists() or BACKUP.is_symlink():
        raise RuntimeError('Backup already exists; use status or rollback, not apply again.')
    snapshot = run(['getfacl', '-p', '--', *map(str, paths)], capture_output=True).stdout
    fd = os.open(BACKUP, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w') as f:
        f.write(snapshot)
        f.flush()
        os.fsync(f.fileno())
    try:
        for p in paths:
            # Keep the existing ACL mask; do not broaden another user's access.
            run(['setfacl', '-n', '-m', f'u:{KIOSK}:---', '--', str(p)])
        verify(paths)
    except BaseException:
        restore()
        raise
    print('ACL protection applied and traversal checked.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'apply', 'status', 'rollback'])
    args = parser.parse_args()
    if os.geteuid() != 0:
        raise SystemExit('Run with sudo.')
    if args.action == 'rollback':
        restore()
        return
    paths = targets()
    for p in paths:
        print(f'{p}: kiosk traversal={accessible(KIOSK,p)}, owner traversal={accessible(OWNER,p)}')
    if args.action == 'apply':
        apply(paths)
    elif args.action == 'status':
        verify(paths)
        print('ACL protection verified.')
    else:
        print('Preflight OK. No changes made.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as e:
        raise SystemExit(str(e))
