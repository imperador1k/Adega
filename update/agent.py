"""Runs as the maintenance user. Socket activation only, no network listener."""
import threading,contextlib,datetime,http.client,json,os,pwd,re,shutil,socket,ssl,struct,subprocess,sys,time
from pathlib import Path
from .bundle import require, encode
from .transaction import Store,atomic,backup
from .client import check,install,failure
from deployment.autonomous import lan_address,bridge_identity

ROOT=Path('/opt/adega-update/runtime')
BASE=ROOT.parent
HOME=Path.home()
CONFIG=ROOT/'config.json'
PUB=ROOT/'release.pem'
HOST='adega-connect.duckdns.org'
WEB='adega-remote-web'
CORE='adega-kiosk-core'
VENV=HOME/'adega-pilot-v06/.venv/bin/python'
TEXT={'EMPTY':'Ainda não há uma publicação neste canal','READY':'Configurado','CHECK':'A procurar atualizações','CURRENT':'Sistema atualizado','DOWNLOAD':'A transferir','STAGED':'Pronto para instalar','OFFER':'Atualização disponível','DEFER':'Atualização adiada','BUSY':'A aguardar o fim da utilização ou alimentação segura','SWITCH':'A instalar e validar','OK':'Atualização concluída','RECOVERED':'Recuperação automática','REPAIR':'Verificar serviços após recuperação','SPACE':'Espaço insuficiente','SIGNATURE':'Assinatura inválida','REPLAY':'Versão antiga rejeitada','OFFLINE':'Sem ligação à distribuição','ERROR':'Falha de validação','HELD':'Versão retida após recuperação','TLS':'Certificado recusado','HASH':'Ficheiro danificado','INCOMPATIBLE':'Pacote incompatível'}
def web(path):
    with socket.create_connection((lan_address(),9445),timeout=3) as raw,ssl.create_default_context().wrap_socket(raw,server_hostname=HOST) as tls:
        tls.sendall(f'GET {path} HTTP/1.1\r\nHost: {HOST}:9445\r\nConnection: close\r\n\r\n'.encode())
        r=http.client.HTTPResponse(tls)
        r.begin()
        require(r.status==200,'HTTP')
        return r.read(65536)

def tv():
    with socket.socket(socket.AF_UNIX) as c:
        c.settimeout(2)
        c.connect('\0adega-update-gtk')
        uid=struct.unpack('3i',c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]
        require(uid==pwd.getpwnam('adega-kiosk').pw_uid)
        return json.loads(c.recv(1024))

class Machine:
    def __init__(self,auto=False):
        self.auto=auto
    def safe(self):
        require(not (BASE/'maintenance').exists() and bridge_identity(),'BUSY')
        g=tv()
        require(g['safe'] and (not self.auto or g['idle']),'BUSY')
        require(json.loads(web('/api/party/screen'))['phase']=='idle','BUSY')
        require(any(p.read_text().strip()=='1' for p in Path('/sys/class/power_supply').glob('*/online') if (p.parent/'type').read_text().strip()=='Mains'),'BUSY')
    def in_use(self):
        # A partial update does not restart the unchanged GTK, Web or Core.
        # Keep their loaded trees until those processes have moved on.
        keep={tv()['version']}
        for unit in (CORE,WEB):
            pid=int(subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','--value'],timeout=4))
            require(pid>1,'BUSY')
            proc=Path('/proc')/str(pid)
            for task in [proc,*[Path('/proc')/child for child in (proc/'task'/str(pid)/'children').read_text().split()]]:
                path=(task/'cwd').resolve(strict=True)
                if path.is_relative_to(ROOT):keep.add(path.relative_to(ROOT).parts[0])
        return keep

    def validate(self,dest):
        for f in dest.rglob('*.py'):compile(f.read_bytes(),str(f),'exec')
        require((dest/'tv/launcher.py').is_file() and (dest/'core/backend/core_v2/kiosk_server.py').is_file())
        subprocess.run([VENV,'-B','-m','afterhours.manage','validate'],cwd=dest/'server',timeout=30,check=True)
    def activate(self,parts):
        services=[]
        if 'os' in parts:atomic(ROOT/'reload',os.readlink(ROOT/'current').encode(),0o644)
        if 'core' in parts:services.append(CORE)
        if set(parts)&{'web','engine','content'}:services.append(WEB)
        if services:subprocess.run(['systemctl','--user','restart',*services],check=True,timeout=40)
        for _ in range(18):
            time.sleep(2)
            try:
                require(tv()['version']==os.readlink(ROOT/'current') or 'os' not in parts)
                require(bridge_identity() and json.loads(web('/api/party/catalog'))['protocol']==8)
                require(b'play.js' in web('/after/') and b'function' in web('/after/play.js'))
                require(json.loads(web('/api/v2/kiosk/health'))['bridge'] is True)
                return
            except Exception:continue
        raise RuntimeError('HEALTH')

def report(s):
    v=s['slots'][s['active']]['versions']
    text=TEXT.get(s['status'],'A verificar')+' · '+('Estável' if s['channel']=='stable' else 'Beta')+' · '+{'download':'Transferir','auto':'Automático','check':'Apenas verificar'}[s['mode']]
    text+='\n'+'   '.join(k+' '+value for k,value in v.items())
    if s.get('candidate') and s['status'] in ('OFFER','DOWNLOAD','STAGED','BUSY','DEFER'):text+='\n'+s['offered']+' · '+s['notes'][:480]
    for event in s['history'][:3]:
        text+='\n'+time.strftime('%d/%m %H:%M',time.localtime(event['finished']))+' · '+TEXT.get(event['result'],'Verificar')
    text+='\nLivre · %.1f GiB'%(shutil.disk_usage(ROOT).free/1073741824)
    return dict(summary=text,candidate=s.get('candidate','') if s['status'] in ('STAGED','DEFER','BUSY') else '',
        status=s['status'],last=s['last'],next=s['next'],free=shutil.disk_usage(ROOT).free,size=s.get('size',0),history=s['history'][:3])

def operation(store,action,candidate='',owner=False):
    s=store.read()
    if action=='status':return
    config=json.loads(CONFIG.read_bytes())
    with store.lock():
        machine=Machine(action=='timer')
        if 'pending' in store.read():
            store.recover(machine)
            (ROOT/'maintenance').unlink(missing_ok=True)
            return
        s=store.read()
        if action in ('stable','beta','auto','download','manual'):
            require(owner,'OWNER')
            if action in ('stable','beta'):
                s.update(channel=action,candidate='',status='READY',next=0,last=0)
            else:s['mode']='check' if action=='manual' else action
            store.save(s)
            return
        if action in ('install','defer'):
            require(s['status'] in ('STAGED','DEFER','BUSY') and candidate and candidate==s.get('candidate'),'STALE')
        if action=='defer':
            s.update(status='DEFER',defer=int(time.time())+86400)
            store.save(s)
            return
        if action in ('timer','check','fetch'):
            auto=action=='timer' and s['mode']=='auto' and time.localtime().tm_hour in config['hours'] and time.time()>s.get('defer',0)
            if action!='timer' or time.time()>=s['next']:
                check(store,config,PUB,action!='timer',action=='fetch')
            s=store.read()
            if not auto or s['status'] not in ('STAGED','BUSY'):return
            action,candidate='install',s['candidate']
        require(action=='install' or (action=='rollback' and owner),'OWNER')
        gate=ROOT/'maintenance'
        atomic(gate,b'1',0o644)
        try:
            machine.safe()
            folder=ROOT/'backups'
            folder.mkdir(mode=0o700,exist_ok=True)
            for db in (HOME/'.local/state/adega-after-hours/party.sqlite3',HOME/'.adega-pilot/identity.sqlite3'):
                tmp=folder/(db.name+'.tmp')
                tmp.unlink(missing_ok=True)
                backup(db,tmp)
                if tmp.exists():os.replace(tmp,folder/db.name)
            if action=='rollback':store.rollback(machine)
            else:install(store,PUB,candidate,machine)
        finally:
            if 'pending' not in store.read():gate.unlink(missing_ok=True)

def main():
    require(os.getuid()==pwd.getpwnam('imperador1k').pw_uid!=0)
    os.umask(0o077)
    store=Store(ROOT)
    try:
        with store.lock():
            if 'pending' in store.read():store.recover(Machine())
            (ROOT/'maintenance').unlink(missing_ok=True)
    except BlockingIOError:
        pass
    def run(action,candidate='',owner=False):
        try:operation(store,action,candidate,owner)
        except Exception as e:
            code='TLS' if isinstance(e,ssl.SSLError) else 'OFFLINE' if isinstance(e,OSError) else str(e) if str(e) in TEXT else 'ERROR'
            print(code,flush=True)
            if not isinstance(e,BlockingIOError):
                with contextlib.suppress(BlockingIOError),store.lock():
                    failure(store,code)
    require(sys.argv[1:] in ([],['recover'],['timer']),'ARGUMENT')
    if sys.argv[1:] == ['recover']:return
    if sys.argv[1:] == ['timer']:
        run('timer')
        return
    with socket.socket(fileno=3) as listener:
        worker=None
        listener.settimeout(12)
        while True:
            try:conn,_=listener.accept()
            except TimeoutError:
                if worker and worker.is_alive():continue
                return
            with conn:
                conn.settimeout(1)
                try:
                    uid=struct.unpack('3i',conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]
                    require(uid in (os.getuid(),pwd.getpwnam('adega-kiosk').pw_uid))
                    data=json.loads(conn.recv(512))
                    require(isinstance(data,dict) and set(data)<={'action','candidate'})
                    require(re.fullmatch('(?:[0-9a-f]{64})?',data.get('candidate','')))
                    op=data['action']
                    owner=uid==os.getuid()
                    require(op in ('status','check','fetch','defer','install') or owner and op in ('beta','stable','auto','manual','download','rollback'))
                    if op!="status" and worker and worker.is_alive():
                        conn.sendall(encode(dict(report(store.read()),summary="Operação em curso. Aguarda antes de repetir."))+b"\n")
                        continue
                    conn.sendall(encode(report(store.read()))+b'\n')
                except Exception:continue
            if op!="status":
                worker=threading.Thread(target=run,args=(op,data.get("candidate",""),owner))
                worker.start()

if __name__ == '__main__':
    main()
