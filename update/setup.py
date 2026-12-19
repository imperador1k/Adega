"""Install the user components only. Service activation is an explicit separate step."""
import argparse,hashlib,os,pwd,re,subprocess
from pathlib import Path
from .bundle import sources,require,sha,encode,revision
from .transaction import Store,atomic
from .agent import ROOT,HOME,Machine,WEB,CORE

APP=Path(__file__).resolve().parents[1]
UNITS=HOME/'.config/systemd/user'
CODE=HOME/'.local/share/adega-update'
BASE=HOME/'.local/share/adega-rc8'
def files():
    for path in (APP/'update/units').iterdir():
        if path.suffix=='.conf':
            unit={'core':CORE,'web':WEB}[path.stem]
            yield UNITS/(unit+'.service.d')/'97-adega-update.conf',path
        else:yield UNITS/path.name,path
    for folder in ['update','deployment']:
        for path in (APP/folder).glob('*.py'):
            if folder=='deployment' and path.name!='autonomous.py':continue
            yield CODE/folder/path.name,path

def verify_files():
    for output,src in files():
        require(not output.is_symlink() and output.read_bytes()==src.read_bytes(),'DRIFT')

def service(unit):
    return subprocess.check_output(['systemctl','--user','show',unit,'-p','WorkingDirectory','--value'],text=True).strip()

def diagnose():
    current=service(WEB)
    print('Remote Web',current)
    for n in ('90-party-integration','95-party-final','96-adega-rc8','97-adega-update'):
        print(n,(UNITS/(WEB+'.service.d')/(n+'.conf')).is_file())
    if current==str(BASE):
        require((BASE/'service.conf').read_bytes()==(UNITS/(WEB+'.service.d/96-adega-rc8.conf')).read_bytes())
        subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=BASE,check=True)
    elif current==str(BASE.parent/'adega-party-final'):print('RC7 detetada. Conclui a RC8 primeiro.')
    return current

def install(root,osroot,pub,pin,origin):
    store=Store(root)
    require(sha(pub.read_bytes())==pin and re.fullmatch(r'https://[A-Za-z0-9.-]+(:[0-9]+)?(/[A-Za-z0-9_-]+)*',origin),'CONFIG')
    key=subprocess.check_output(['openssl','pkey','-pubin','-in',pub,'-outform','DER'])
    require(len(key)==44 and key.startswith(bytes.fromhex('302a300506032b6570032100')),'PUBLIC_KEY')
    config=encode(dict(origin=origin,hours=[4,5]))
    if (root/'installed').exists():
        verify_files()
        require((root/'release.pem').read_bytes()==pub.read_bytes() and (root/'config.json').read_bytes()==config)
        s=store.read()
        store.verify(s,s['active'])
        return
    targets=list(files())
    require(all(not os.path.lexists(out) for out,_ in targets),'COLLISION')
    require(not store.state.exists(),'INCOMPLETE')
    store.seed(sources(APP,osroot))
    Machine().validate((root/'current').resolve())
    atomic(root/'release.pem',pub.read_bytes())
    atomic(root/'config.json',config)
    written=[]
    try:
        for output,src in targets:
            output.parent.mkdir(parents=True,exist_ok=True)
            with output.open('xb') as f:
                written.append(output)
                f.write(src.read_bytes())
        verify_files()
        atomic(root/'installed',b'9')
    except BaseException:
        for out in written:out.unlink()
        raise

def main():
    os.umask(0o077)
    require(os.getuid()==pwd.getpwnam('imperador1k').pw_uid!=0)
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['doctor','install','verify','detach'])
    p.add_argument('--os',type=Path)
    p.add_argument('--public',type=Path)
    p.add_argument('--pin')
    p.add_argument('--origin')
    a=p.parse_args()
    current=diagnose()
    if a.action=='doctor':return
    if a.action=='install':
        revision(APP)
        revision(a.os)
        if not (ROOT/'installed').exists():
            require(current==str(BASE) and service(CORE)==str(HOME/'adega-pilot-v06'),'BASE')
        install(ROOT,a.os,a.public,a.pin,a.origin)
    elif a.action=='verify':
        verify_files()
        require(current==str(ROOT/'current/server') and service(CORE)==str(CODE),'BASE')
        store=Store(ROOT)
        store.verify(store.read(),store.read()['active'])
        Machine().activate([])
    else:
        verify_files()
        require('pending' not in Store(ROOT).read())
        for output,_ in files():output.unlink()
        (ROOT/'installed').rename(ROOT/'detached')
    print('ADEGA Update · OK')

if __name__=='__main__':main()
