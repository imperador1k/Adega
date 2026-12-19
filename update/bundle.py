"""Portable deterministic packages. Only authentication uses external OpenSSL 3."""
import argparse, base64, hashlib, json, os, re, stat, subprocess, tempfile, time, zipfile
from pathlib import Path, PurePosixPath

PARTS=('os','core','engine','web','content')
COMPAT={'api':2,'party':8,'schema':1,'layout':9,'minAndroid':7}
LIMIT=64*1024**2
def require(condition,reason='FORMAT'):
    if not condition: raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def encode(data):
    return json.dumps(data,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()

def name(path):
    require(type(path)==str and len(path)<=180 and all(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*',p) for p in path.split('/')),'PATH')
    require(path.endswith(('.py','.json','.html','.css','.js','.svg','.ttf','.jpg','.txt','.woff2','.webp','.png','.webmanifest','.sql')),'EXT')
    if path.startswith('tv/adega_ui/') or path in ('tv/kiosk_remote.py','tv/launcher.py'): return 'os'
    if path=='core/backend/migrations/001_initial.sql':return 'core'
    if path.startswith('core/backend/core_v2/') and path.endswith('.py'): return 'core'
    if path.startswith('server/afterhours/packs/') and path.endswith('.json'): return 'content'
    if path.startswith(('server/web_remote/','server/afterhours/static/')): return 'web'
    if path.startswith(('server/afterhours/','server/deployment/')) and path.endswith('.py'):return 'engine'
    raise ValueError('PATH')

def sources(app,osroot):
    for prefix,root in [('tv',osroot),('server',app),('core',app)]:
        if prefix=='tv':
            expected=json.loads((root/'scripts/release.json').read_text())
            paths=list(expected)
        elif prefix=='core':
            paths=['backend/migrations/001_initial.sql']+[str(p.relative_to(root)).replace(os.sep,'/') for p in (root/'backend/core_v2').glob('*.py')]
        else:
            paths=['deployment/'+f+'.py' for f in ('web_autonomous','web_remote','autonomous')]
            paths+=[p.relative_to(root).as_posix() for d in ('afterhours','web_remote') for p in (root/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='simulate.py']
        tracked=set(subprocess.check_output(['git','-C',root,'ls-files','-z']).decode().split('\0'))
        require(set(paths)<=tracked,'UNTRACKED')
        for f in sorted(paths):
            path=root/f
            require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()))
            data=path.read_bytes()
            if prefix=='tv':require(sha(data)==expected[f],'OS_HASH')
            key=prefix+'/'+f
            name(key)
            yield key,data

def validate(m,channel,now):
    require(m.keys()==set('schema channel sequence version created expires notes commits compatibility files size sha256 parts'.split()))
    require(m['schema']==1 and m['channel']==channel and channel in ('stable','beta','development'))
    require(m['compatibility']==COMPAT,'INCOMPATIBLE')
    require(re.fullmatch(r'\d+\.\d+(?:\.\d+)?(?:-[a-zA-Z0-9.-]+)?',m['version']) and len(m['version'])<=48)
    require(type(m['sequence']) is int and 0<m['sequence']<2**53)
    require(type(m['created']) is int and type(m['expires']) is int and m['created']<=now+300 and now<m['expires']<=m['created']+31*86400,'EXPIRED')
    require(0<len(m['notes'])<=2000 and type(m['notes']) is str)
    require(set(m['commits'])=={'Adega','ADEGA-OS','Adega-Website'} and all(re.fullmatch('[a-f0-9]{40}',x) for x in m['commits'].values()))
    require(type(m['size']) is int and 0<m['size']<=LIMIT and re.fullmatch('[a-f0-9]{64}',m['sha256']))
    require(0<len(m['files'])<=512 and all(re.fullmatch('[a-f0-9]{64}',x) for x in m['files'].values()))
    require(sorted({name(k) for k in m['files']})==m['parts'])

def package(items,out,parts,**metadata):
    out.mkdir(parents=True,exist_ok=False)
    hashes={}
    file=out/'candidate.zip'
    with zipfile.ZipFile(file,'x') as z:
        for path,data in sorted(items):
            if name(path) not in parts:continue
            require(path not in hashes)
            hashes[path]=sha(data)
            z.writestr(zipfile.ZipInfo(path),data)
    digest=sha(file.read_bytes())
    m=dict(schema=1,parts=sorted(parts),compatibility=COMPAT,files=hashes,size=file.stat().st_size,sha256=digest,**metadata)
    validate(m,m['channel'],int(time.time()))
    file.rename(out/(digest+'.zip'))
    (out/'unsigned.json').write_bytes(encode(m))
    return m

def authenticate(envelope,pub,channel):
    require(len(envelope)<=160000)
    row=json.loads(envelope)
    raw=base64.b64decode(row['manifest'],validate=True)
    sig=base64.b64decode(row['signature'],validate=True)
    require(len(sig)==64 and len(raw)<=100000,'SIGNATURE')
    with tempfile.TemporaryDirectory() as tmp:
        msg=Path(tmp)/'message'
        msg.write_bytes(raw)
        signature=msg.with_suffix('.sig')
        signature.write_bytes(sig)
        ok=subprocess.run(['openssl','pkeyutl','-verify','-pubin','-inkey',str(pub),'-rawin','-in',str(msg),'-sigfile',str(signature)],capture_output=True,timeout=8)
        require(ok.returncode==0,'SIGNATURE')
    m=json.loads(raw)
    require(encode(m)==raw,'CANONICAL')
    validate(m,channel,int(time.time()))
    return m

def unpack(file,m,dest):
    require(file.is_file() and not file.is_symlink() and file.stat().st_size==m['size'] and sha(file.read_bytes())==m['sha256'],'HASH')
    with zipfile.ZipFile(file) as z:
        require(sorted(z.namelist())==sorted(m['files']),'FILES')
        require(sum(i.file_size for i in z.infolist())<=LIMIT,'SIZE')
        for i in z.infolist():
            require(i.filename==i.orig_filename and i.compress_type==zipfile.ZIP_STORED and i.compress_size==i.file_size and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),'TYPE')
            require(name(i.filename) in m['parts'])
            data=z.read(i)
            require(sha(data)==m['files'][i.filename],'FILE_HASH')
            target=dest/i.filename
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as f:f.write(data)
            target.chmod(0o644)

def revision(root):
    require(not subprocess.check_output(['git','-C',root,'status','--porcelain']).strip(),'DIRTY')
    return subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],text=True).strip()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('os',type=Path)
    p.add_argument('site',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--parts',default=','.join(PARTS))
    p.add_argument('--version',required=True)
    p.add_argument('--channel',choices=['beta','stable','development'],default='development')
    p.add_argument('--sequence',type=int,required=True)
    p.add_argument('--notes',required=True)
    args=p.parse_args()
    app=Path(__file__).resolve().parents[1]
    commits={k:revision(v) for k,v in zip(('Adega','ADEGA-OS','Adega-Website'),(app,args.os,args.site))}
    now=int(time.time())
    m=package(sources(app,args.os),args.output,args.parts.split(','),version=args.version,channel=args.channel,commits=commits,sequence=args.sequence,notes=args.notes,created=now,expires=now+30*86400)
    print(m['sha256'],m['size'],sha(encode(m)))
