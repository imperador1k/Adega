"""Generate a small, reversible maintenance script from two reviewed Git trees."""
import base64,hashlib,json,subprocess,sys
from pathlib import Path

BASE='68d41f9506861073b3c3757431d233dcfc2c8cb5'
FILES=('agent.py','client.py')
def build(out):
    def read(rev,path):
        return subprocess.check_output(['git','show',rev+':update/'+path])
    data={name:[base64.b64encode(read(rev,name)).decode() for rev in (BASE,'HEAD')] for name in FILES}
    source=Path(__file__).read_text(encoding='utf8').split('# BEGIN ACER\n',1)[1]
    with open(out,'xb') as f:f.write(('PAYLOAD='+repr(data)+'\n'+source).encode())
    print(hashlib.sha256(Path(out).read_bytes()).hexdigest())

if __name__=='__main__' and 'PAYLOAD' not in globals():
    build(sys.argv[1])
    sys.exit()

# BEGIN ACER
import os,json,socket,sys,tempfile,subprocess,base64,hashlib,shutil
from pathlib import Path
home=Path.home()
code=home/'.local/share/adega-update'
root=Path('/opt/adega-update/runtime')
override=home/'.config/systemd/user/adega-update.service.d/10-entrypoint.conf'
backup=home/'.local/state/adega-rc91-backup'
expected=b'[Service]\nExecStart=\nExecStart=/usr/bin/python -B -c "from update.agent import main; main()"'
def require(ok):
    if not ok:raise RuntimeError('Estado inesperado. Preserva as cópias e verifica a instalação.')
def unit(*args,check=True):
    return subprocess.run(['systemctl','--user',*args],check=check,capture_output=True,text=True,timeout=40)
def write(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,path)
def probe():
    with socket.socket(socket.AF_UNIX) as c:
        c.settimeout(8)
        c.connect(str(root/'updates.sock'))
        c.sendall(b'{"action":"status"}')
        report=json.loads(c.makefile('rb').readline(32768))
        print(report['status'])
def activate():
    unit('daemon-reload')
    unit('reset-failed','adega-update.service','adega-update.socket',check=False)
    unit('start','adega-update.socket')
    probe()
def stop():
    for name in ('adega-update.timer','adega-update-check.service'):
        require(unit('is-active',name,check=False).stdout.strip()=='inactive')
    require('pending' not in json.loads((root/'state.json').read_bytes()) and not (root/'maintenance').exists())
    unit('stop','adega-update.socket','adega-update.service')
def migrate(action):
    import pwd
    require(os.getuid()==pwd.getpwnam('imperador1k').pw_uid!=0)
    os.umask(0o077)
    require(action in ('check','install','rollback','verify'))
    require(hashlib.sha256((root/'release.pem').read_bytes()).hexdigest()=='3e7daee0d54f5b5b3cfc0a45608112023d62f00615139a44daa5ddfa1ab1fcec')
    require(json.loads((root/'config.json').read_bytes())['origin']=='https://adega-site-kappa.vercel.app/updates')
    paths={code/'update'/k:tuple(map(base64.b64decode,v)) for k,v in PAYLOAD.items()}
    for path,(old,new) in paths.items():
        require(path.resolve()==path and path.read_bytes() in (old,new))
        compile(new,str(path),'exec')
    if os.path.lexists(override):require(override.resolve()==override and override.read_bytes().strip()==expected)
    current=all(p.read_bytes()==v[1] for p,v in paths.items())
    if action=='verify' or action=='install' and current and not override.exists():
        require(current and not override.exists())
        return probe()
    if action=='check':
        print('RC9.1' if current else 'RC9','override',override.exists())
        return
    if action=='install':
        require(all(p.read_bytes()==v[0] for p,v in paths.items()) and override.exists())
        backup.mkdir(parents=True,exist_ok=True)
        require(backup.resolve()==backup)
        for p in [*paths,override]:
            dest=backup/p.name
            if not dest.exists():write(dest,p.read_bytes())
            require(dest.read_bytes()==p.read_bytes())
    for p,v in paths.items():require((backup/p.name).read_bytes()==v[0])
    original=(backup/override.name).read_bytes()
    require(original.strip()==expected)
    stop()
    try:
        if action=='install':
            for p,v in paths.items():write(p,v[1])
            override.unlink()
            activate()
            return
    except Exception:
        unit('stop','adega-update.socket','adega-update.service')
        for p,v in paths.items():write(p,v[0])
        write(override,original)
        activate()
        raise
    for p,v in paths.items():write(p,v[0])
    write(override,original)
    activate()
if __name__=='__main__':migrate(sys.argv[1])
