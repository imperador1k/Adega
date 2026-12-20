"""Small outbound client. Never import or execute a candidate during download."""
import http.client,json,os,re,shutil,ssl,tempfile,time,urllib.parse
from pathlib import Path
from .bundle import authenticate,require,sha,LIMIT
from .transaction import atomic

def fetch(url,limit,context=None):
    target=urllib.parse.urlsplit(url)
    require(target.scheme=='https' and target.hostname and not (target.query or target.fragment or target.username or target.password),'ORIGIN')
    conn=http.client.HTTPSConnection(target.hostname,target.port,context=context or ssl.create_default_context(),timeout=15)
    try:
        conn.request('GET',target.path,headers={'Accept-Encoding':'identity','Cache-Control':'no-cache'})
        response=conn.getresponse()
        if response.status==404 and target.path.endswith('/manifest.json'):
            raise ValueError('EMPTY')
        require(response.status==200 and response.getheader('Content-Encoding','identity')=='identity','HTTP')
        mime='application/json' if target.path.endswith('.json') else 'application/zip'
        require(response.headers.get_content_type()==mime,'MIME')
        length=int(response.getheader('Content-Length','-1'))
        require(0<length<=limit,'SIZE')
        data=response.read(length+1)
        require(len(data)==length,'INCOMPLETE')
        return data
    finally:conn.close()

def check(store,config,pub,manual=False,download=False):
    s=store.read()
    now=int(time.time())
    if not manual and now<s['next']:return
    if manual and now-s['last']<30 and not download:return
    cache=store.root/'candidate'
    channel=s['channel']
    origin=config['origin'].rstrip('/')+'/'+channel+'/'
    try:
        env=fetch(origin+'manifest.json',160000)
    except ValueError as exc:
        if str(exc)!='EMPTY':raise
        s.update(last=now,next=now+21600,status='EMPTY',candidate='',size=0)
        store.save(s)
        return
    m=authenticate(env,pub,channel)
    sequence=m['sequence']
    seen=s.get('seen',{})
    require(sequence>=max(seen.get('sequence',0),s['high']),'REPLAY')
    if sequence==seen.get('sequence'):require(sha(env)==seen['digest'],'REPLAY')
    s.update(last=now,next=now+21600,failures=0,seen=dict(sequence=sequence,digest=sha(env)))
    if sequence==s['high']:
        s.update(status='CURRENT' if s['active'].startswith(f'release-{sequence}-') else 'HELD',candidate='')
        store.save(s)
        return
    s.update(candidate=sha(env),notes=m['notes'],size=m['size'],offered=m['version'],status='OFFER')
    atomic(store.root/'manifest',env)
    store.save(s)
    if download or s['mode']!='check':
        if not cache.is_file() or cache.stat().st_size!=m['size'] or sha(cache.read_bytes())!=m['sha256']:
            require(shutil.disk_usage(store.root).free>LIMIT*4,'SPACE')
            s['status']='DOWNLOAD'
            store.save(s)
            data=fetch(origin+m['sha256']+'.zip',m['size'])
            require(len(data)==m['size'] and sha(data)==m['sha256'],'HASH')
            atomic(cache,data)
        s['status']='STAGED'
        store.save(s)

def install(store,pub,candidate,hooks):
    s=store.read()
    env=(store.root/'manifest').read_bytes()
    require(candidate==s.get('candidate')==sha(env) and s['seen']['digest']==candidate,'STALE')
    store.apply(env,pub,store.root/'candidate',hooks)

def failure(store,code):
    s=store.read()
    if s['status'] in ('RECOVERED','REPAIR') or 'pending' in s:return
    s['failures']=min(6,s.get('failures',0)+1)
    s['next']=int(time.time())+min(21600,300*2**s['failures'])
    s['status']=code
    store.save(s)
