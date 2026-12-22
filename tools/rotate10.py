"""One-time owner SSH maintenance. No network, private keys or service changes."""
import argparse
import fcntl
import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path

ROOT = Path('/opt/adega-update/runtime')
OLD = '3e7daee0d54f5b5b3cfc0a45608112023d62f00615139a44daa5ddfa1ab1fcec'
NEW = 'bed5289ed3d4c1d19d022733b8078c82eee99433d13a1de4decf2ff22dba3c58'
PUBLIC = b"""-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEAsAwdd8Fl6gGsjfDPAcEEtMLRpJg1nLDfF8JXaBzXRhc=
-----END PUBLIC KEY-----
"""


def require(ok):
    if not ok:
        raise ValueError('Estado inesperado. Verifica chave, proprietário e atualização em curso.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid() and
            stat.S_IMODE(s.st_mode) == 0o600 and s.st_nlink == 1)
    return path.read_bytes()


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def rotate(root, action):
    require(root.resolve() == root and root.stat().st_uid == os.getuid()
            and not root.stat().st_mode & 0o022 and digest(PUBLIC) == NEW)
    key = root / 'release.pem'
    backup = root / 'release-system9.bak'
    with os.fdopen(os.open(root / 'lock', os.O_RDWR | os.O_NOFOLLOW), 'r+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        current = read(key)
        state = json.loads((root / 'state.json').read_bytes())
        require(digest(current) in (OLD, NEW) and not state.get('pending')
                and not (root / 'maintenance').exists())
        if action == 'check':
            return digest(current)
        require(state['high'] == 1 and state['seen']['sequence'] == 1 and
                state['seen']['digest'] == 'ca7165f89a4a656e94b977f62dff0acfab0190a7b2952efef95e6b9603eac6a8')
        if not os.path.lexists(backup):
            require(action == 'install' and digest(current) == OLD)
            write(backup, current)
        previous = read(backup)
        require(digest(previous) == OLD)
        target = PUBLIC if action == 'install' else previous
        if current != target:
            write(key, target)
        require(read(key) == target)
        return digest(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('check', 'install', 'rollback'))
    args = parser.parse_args()
    require(os.getuid() != 0)
    print(rotate(ROOT, args.action))
