"""Audit Windows hooks and refresh the installed Web-capable worker, without touching DPAPI."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

REV = '5d26daa677053e82dd2c50fda2f730b722c0b713'


def check(ok, reason):
    if not ok:
        raise SystemExit(reason)


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def normalized(data):
    return data.replace(b'\r\n', b'\n')


def atomic(file, data):
    with tempfile.NamedTemporaryFile(dir=file.parent, delete=False) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
    try:
        os.replace(tmp.name, file)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def audit(home):
    config = json.loads((home / 'config.json').read_bytes())
    root = Path(config['root'])
    check(Path(config['state']).resolve() == home.resolve() and (home/'enabled').is_file(),
          'Publicador não está ativo aqui.')
    for repo in ('Adega', 'ADEGA-OS'):
        folder = root / repo
        branch = git(folder, 'branch','--show-current').strip()
        head = git(folder, 'rev-parse','HEAD').decode().strip()
        print(repo, branch.decode(), head[:12])
        check(branch == b'beta/sofa', 'Branch inesperada')
        hook = Path(git(folder,'rev-parse','--path-format=absolute','--git-path','hooks/post-commit').decode().strip())
        text = hook.read_text(encoding='utf8')
        check('# ADEGA-Beta-v1' in text and 'enqueue '+repo in text and
              (home/'beta.py').as_posix().lower() in text.lower(), 'Revê o hook de '+repo)
    app = root / 'Adega'
    for name in ('Sign.ps1','update/bundle.py','update/__init__.py','beta.py'):
        path = name if name.startswith('update/') else 'tools/commit-beta/'+name
        expected = git(app,'show',REV+':'+path)
        old = (home/name).read_bytes()
        if normalized(old) != normalized(expected):
            check(name == 'beta.py', 'Dependência divergente: '+name)
            check(normalized(old) == normalized(git(app,'show',config['manager']+':'+path)),
                  'Publicador personalizado. Preservado.')
    check(b'afterhours/static/' in expected and b'web_remote/' in expected, 'Sem suporte Web')
    return config, old, expected


def main():
    import msvcrt
    check(sys.argv[1:] in ([], ['--apply']), 'Usa --apply ou nenhum argumento')
    home = Path(os.environ['LOCALAPPDATA'])/'ADEGA-Beta'
    with (home/'publish.lock').open('a+b') as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        cfg, old, new = audit(home)
        if normalized(old) == normalized(new):
            print('Publicador com suporte Web confirmado.')
            return
        print('Atualização Web disponível.')
        if not sys.argv[1:]:
            return
        compile(new, 'beta.py', 'exec')
        backup = home/('beta.py.'+hashlib.sha256(old).hexdigest()+'.bak')
        if not backup.exists():
            atomic(backup, old)
        check(backup.read_bytes() == old, 'Backup divergente')
        original = (home/'config.json').read_bytes()
        check(json.loads(original) == cfg, 'Configuração alterada durante a auditoria')
        cfg['manager'] = REV
        try:
            atomic(home/'beta.py', new)
            atomic(home/'config.json', json.dumps(cfg).encode())
            audit(home)
        except BaseException:
            atomic(home/'beta.py', old)
            atomic(home/'config.json', original)
            raise
        print('Publicador atualizado. Hooks e credenciais preservados.')


if __name__ == '__main__':
    main()
