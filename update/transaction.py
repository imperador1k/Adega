"""One durable switch for a complete compatible snapshot. No migrations or root hooks."""
import contextlib, json, os, shutil, sqlite3, stat, tempfile, time
from pathlib import Path
from .bundle import PARTS, encode, require, sha, name, unpack, authenticate, LIMIT

def syncdir(folder):
    if os.name=="nt":return
    fd=os.open(folder,os.O_DIRECTORY|os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

def atomic(path,data,mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
        if os.name!="nt":os.fchmod(f.fileno(),mode)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,path)
    syncdir(path.parent)

def protected(path):
    s=path.lstat()
    require(stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and not s.st_mode&0o022,'PERMISSIONS')

def index(root):
    protected(root)
    result={}
    for path in root.rglob('*'):
        if path.is_dir():
            protected(path)
            continue
        st=path.lstat()
        require(st.st_uid==os.getuid() and not st.st_mode&0o022 and stat.S_ISREG(st.st_mode) and st.st_nlink==1,'PERMISSIONS')
        k=path.relative_to(root).as_posix()
        name(k)
        result[k]=sha(path.read_bytes())
    return result

def backup(source,dest):
    if not source.exists():return
    require(not source.is_symlink() and not dest.exists())
    with contextlib.closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src, contextlib.closing(sqlite3.connect(dest)) as out:
        if source.name=='party.sqlite3':
            require(not src.execute('SELECT 1 FROM checkpoint LIMIT 1').fetchone(),'BUSY')
        src.backup(out)
        require(out.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'SQLITE')

class Store:
    def __init__(self,root):
        self.root=root
        protected(root)
        self.state=root/'state.json'

    @contextlib.contextmanager
    def lock(self):
        import fcntl
        with (self.root/'lock').open('a') as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            yield

    def read(self):
        return json.loads(self.state.read_bytes())

    def save(self,s):
        atomic(self.state,encode(s))

    def point(self,slot):
        link=self.root/'next'
        link.unlink(missing_ok=True)
        link.symlink_to(slot)
        os.replace(link,self.root/'current')
        syncdir(self.root)

    def verify(self,s,slot):
        require(slot in s['slots'] and slot.startswith('release-') and Path(slot).name==slot)
        require(index(self.root/slot)==s['slots'][slot]['files'],'DRIFT')

    def seed(self,items,version='1.0-rc9'):
        require(not self.state.exists() and not os.path.lexists(self.root/'current'))
        slot='release-initial'
        base=self.root/slot
        base.mkdir()
        for k,b in items:
            name(k)
            (base/k).parent.mkdir(exist_ok=True,parents=True)
            atomic(base/k,b,0o644)
        self.permissions(base)
        files=index(base)
        require({name(k) for k in files}==set(PARTS))
        self.save(dict(active=slot,previous=None,high=0,slots={slot:dict(files=files,versions={p:version for p in PARTS})},
                       channel='stable',mode='download',history=[],last=0,next=0,status='READY'))
        self.point(slot)

    @staticmethod
    def permissions(dest):
        dest.chmod(0o711)
        for folder in (dest/'tv',*(dest/'tv').rglob('*')):
            if folder.is_dir():folder.chmod(0o755)
        for private in ('server','core'):(dest/private).chmod(0o700)

    def log(self,s,code):
        t=s.pop('pending')
        s['status']=code
        s['history']=([dict(t,finished=int(time.time()),result=code)]+s['history'])[:15]
        self.save(s)

    def recover(self,hooks):
        s=self.read()
        if 'pending' not in s:return
        t=s['pending']
        self.verify(s,t['old'])
        self.point(t['old'])
        self.log(s,'RECOVERED')
        try:hooks.activate(t['parts'])
        except Exception:
            s['status']='REPAIR'
            self.save(s)
            raise

    def switch(self,s,slot,parts,hooks,size=0):
        old=s['active']
        self.verify(s,old)
        self.verify(s,slot)
        require(os.readlink(self.root/'current')==old,'DRIFT')
        hooks.safe()
        s['pending']=dict(old=old,new=slot,parts=parts,started=int(time.time()),size=size,channel=s['channel'],
            before=s['slots'][old]['versions'],after=s['slots'][slot]['versions'])
        s['status']='SWITCH'
        self.save(s)
        try:
            self.point(slot)
            hooks.activate(parts)
            s['active'],s['previous']=slot,old
            self.log(s,'OK')
        except Exception:
            self.recover(hooks)
            raise

    def rollback(self,hooks):
        s=self.read()
        require('pending' not in s and s['previous'],'NO_PREVIOUS')
        self.switch(s,s['previous'],list(PARTS),hooks)

    def apply(self,envelope,pub,file,hooks):
        s=self.read()
        require('pending' not in s,'RECOVER_FIRST')
        m=authenticate(envelope,pub,s['channel'])
        require(m['sequence']>s['high'],'REPLAY')
        require(shutil.disk_usage(self.root).free>LIMIT*3,'SPACE')
        self.verify(s,s['active'])
        hooks.safe()
        old=self.root/s['active']
        slot='release-'+str(m['sequence'])+'-'+m['sha256'][:16]
        dest=self.root/slot
        schema='core/backend/migrations/001_initial.sql'
        if 'core' in m['parts']:
            require(m['files'].get(schema)==s['slots'][s['active']]['files'].get(schema),'SCHEMA')
        keep=hooks.in_use()
        for key in list(s['slots']):
            if key not in keep and key not in (s['active'],s['previous']):
                stale=self.root/key
                if stale.exists():
                    self.verify(s,key)
                    shutil.rmtree(stale)
                del s['slots'][key]
        # Only clean our own interrupted staging directory.
        if dest.exists():
            require(s.get('staging')==slot,'COLLISION')
            protected(dest)
            shutil.rmtree(dest)
        s['staging']=slot
        self.save(s)
        dest.mkdir(mode=0o700)
        unpack(file,m,dest)
        previous=s['slots'][s['active']]
        for path in previous['files']:
            if name(path) not in m['parts']:
                (dest/path).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(old/path,dest/path)
                (dest/path).chmod(0o644)
        self.permissions(dest)
        files=index(dest)
        require({name(k) for k in files}==set(PARTS))
        hooks.validate(dest)
        for path in dest.rglob('*'):
            if path.is_file():
                with path.open('rb') as f:os.fsync(f.fileno())
        for path in sorted(dest.rglob('*'),reverse=True):
            if path.is_dir():syncdir(path)
        syncdir(dest)
        versions={**previous['versions'],**dict.fromkeys(m['parts'],m['version'])}
        s['slots'][slot]=dict(files=files,versions=versions,commits=m['commits'])
        s.pop('staging')
        s['high']=m['sequence']
        self.switch(s,slot,m['parts'],hooks,m['size'])
