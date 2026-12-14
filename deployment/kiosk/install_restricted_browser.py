#!/usr/bin/env python3
"""Install a root-owned, separately managed copy of Arch Firefox for ADEGA.
Does not change system Firefox or its profile. Run again after Firefox updates.
"""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

BASE = Path('/opt/adega-kiosk-pilot')
SOURCE = Path('/usr/lib/firefox')
GLOBAL = Path('/etc/firefox/policies/policies.json')
POLICY = Path(__file__).with_name('firefox-policies.json')
TARGET = BASE / 'firefox-restricted'

def validate_policy(path):
    p = json.loads(path.read_text())['policies']
    f = p['WebsiteFilter']
    if f['Block'] != ['<all_urls>'] or not f['Exceptions'] or any(not x.startswith('https://') or x == 'https://*/*' for x in f['Exceptions']):
        raise ValueError('Expected a deny-by-default HTTPS allowlist')
    return p

def root_dir(path):
    s = path.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid != 0 or s.st_mode & 0o022:
        raise RuntimeError(f'Unsafe directory: {path}')

def main():
    if os.geteuid() != 0:
        raise SystemExit('Run installer with sudo.')
    root_dir(BASE); root_dir(SOURCE)
    if GLOBAL.exists() or GLOBAL.is_symlink():
        raise SystemExit('Existing global Firefox policy found; stop and inspect before continuing.')
    if not (SOURCE / 'firefox').is_file() or (SOURCE / 'firefox').is_symlink():
        raise SystemExit('Expected native Arch Firefox in /usr/lib/firefox; stop and inspect.')
    validate_policy(POLICY)
    if TARGET.exists() or TARGET.is_symlink():
        root_dir(TARGET)
    # Use a staging directory on the same filesystem; do not overwrite live files.
    with tempfile.TemporaryDirectory(prefix='.firefox-stage-', dir=BASE) as tmp:
        stage = Path(tmp) / 'new'
        subprocess.run(['cp','-a','--reflink=auto',str(SOURCE),str(stage)],check=True)
        root_dir(stage)
        distribution = stage / 'distribution'
        distribution.mkdir(exist_ok=True)
        root_dir(distribution)
        policy_path = distribution / 'policies.json'
        if policy_path.is_symlink():
            raise RuntimeError('Unexpected policy symlink in source installation')
        policy_path.unlink(missing_ok=True)
        shutil.copyfile(POLICY, policy_path)
        policy_path.chmod(0o644)
        old = Path(tmp) / 'old'
        if TARGET.exists():
            TARGET.rename(old)
        try:
            stage.rename(TARGET)
        except BaseException:
            if old.exists(): old.rename(TARGET)
            raise
    print('Restricted Firefox installed:', TARGET / 'firefox')
    print('System Firefox unchanged. Restart launcher after installing its updated code.')

if __name__ == '__main__':
    main()
