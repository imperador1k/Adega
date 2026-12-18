"""Loopback-only integration rehearsal. Uses an ephemeral CA and a real temporary Core."""
import asyncio
import secrets
from backend.core_v2.server import create_app as core_app
from backend.core_v2.identity import IdentityService
import http.client
import json
import logging
from pathlib import Path
import resource
import ssl
import subprocess
import tempfile
import threading
import time

from werkzeug.serving import make_server
from websockets.asyncio.client import connect
from deployment.web_remote import create_app


async def play(n,port,cert,key):
    latency={4:.05,8:.1,12:.15,20:.25}[n]
    origin=f'https://localhost:{port}'
    context=ssl.create_default_context(cafile=str(cert))

    password=secrets.token_urlsafe(24)
    identity=IdentityService(cert.parent/f'core{n}.sqlite')
    identity.bootstrap(password,secrets.token_urlsafe(24))
    # Bind the actual upstream address or fail without contacting any other Core.
    core=make_server('127.0.0.1',8766,core_app(identity),threaded=True)
    threading.Thread(target=core.serve_forever,daemon=True).start()

    def start_web():
        app=create_app('localhost',port,party=cert.parent/f'party{n}.sqlite',address='127.0.0.1')
        server=make_server('127.0.0.1',port,app,threaded=True,ssl_context=(str(cert),str(key)))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        return server
    server=start_web()
    owner=''
    def request(op,data,auth=None,ip='127.0.0.1',expected=200):
        if auth is None:
            auth=owner
        conn=http.client.HTTPSConnection('localhost',port,context=context,timeout=8,source_address=(ip,0))
        try:
            time.sleep(latency/2)
            conn.request('POST',('/api/v2/' if op.startswith('auth/') else '/api/party/')+op,json.dumps(data),headers={
                'Origin':origin,'Content-Type':'application/json','Authorization':auth})
            response=conn.getresponse()
            time.sleep(latency/2)
            assert response.status==expected,(op,response.status)
            if expected!=200: return
            return json.loads(response.read())
        finally:
            conn.close()

    async def join(i):
        result=await asyncio.to_thread(request,'join',dict(name='Pessoa '+str(i),pin=s['pin'],avatar=i%12),'',f'127.0.0.{i+2}')
        return await stream(result['token']),result['token']

    async def stream(k):
        ws=await connect(f'wss://localhost:{port}/api/party/live',ssl=context,origin=origin,proxy=None,close_timeout=2)
        await ws.send(k)
        return ws

    async def wait(ws,phase):
        for _ in range(45):
            state=json.loads(await asyncio.wait_for(ws.recv(),6))
            if state['phase']==phase:
                return state
        raise AssertionError('Missing phase '+phase)

    async def send(pair):
        ws,k=pair
        state=await wait(ws,'answer')
        assert 'answer' not in state and 'result' not in state
        await asyncio.to_thread(request,'answer',dict(room=state['room'],step=state['step'],value=0),'Party '+k)
        assert (await wait(ws,'answer'))['submitted']

    def next_phase(state):
        return request('host',dict(command='next',room=state['room'],step=state['step']))

    try:
        start=time.monotonic()
        login=request('auth/login',dict(account='owner',password=password,device_label='Ensaio'))
        owner='Bearer '+login['access_token']
        config=dict(command='create',rounds=1,category='Portugal',game='quiz',teams=False,difficulty='Todas')
        request('tv',config,'','127.0.0.2',403)
        proposal=request('tv',config,'')
        assert proposal['phase']=='idle'
        approval=dict(command='approve',proposal=proposal['proposal'])
        request('host',approval,'',expected=403)
        s=request('host',approval)
        request('host',approval,expected=400)
        request('join',dict(name='Inválido',pin='x'),'',expected=400)
        def manage(s,cmd,**fields):
            return request('host',dict(command=cmd,room=s['room'],step=s['step'],**fields))
        removed=request('join',dict(name='Sair',pin=s['pin']),'')['token']
        request('host',dict(command='state'),'Party '+removed,expected=403)
        s=manage(s,'remove',index=0,name='Sair')
        request('state',{},'Party '+removed,expected=403)
        pairs=await asyncio.gather(*(join(i) for i in range(n)))
        proposal=request('tv',dict(command='next',step=s['step'],room=s['room']),'')
        s=request('host',dict(command='approve',proposal=proposal['proposal']))
        for ws,_ in pairs:
            await wait(ws,'answer')
        s=manage(s,'pause')
        for ws,_ in pairs:
            await wait(ws,'paused')
        request('answer',dict(room=s['room'],step=s['step'],value=0),'Party '+pairs[0][1],expected=400)
        s=manage(s,'resume')
        await asyncio.gather(*(send(pair) for pair in pairs))
        ws,k=pairs[0]
        await ws.close()
        pairs[0]=(await stream(k),k)
        assert (await wait(pairs[0][0],'answer'))['submitted']
        s=next_phase(s)
        for ws,k in pairs:
            assert len((await wait(ws,'result'))['ranking'])==n
        s=next_phase(s)
        for ws,k in pairs:
            await wait(ws,'podium')
        s=manage(s,'replay')
        for ws,k in pairs:
            lobby=await wait(ws,'lobby')
            assert all(p['score']==0 for p in lobby['players'])
            await ws.close()
        manage(s,'close')
        s=request('host',dict(config,seconds=15))
        token=request('join',dict(name='Voltar',pin=s['pin']),'')['token']
        assert next_phase(s)['duration']==15
        server.shutdown()
        server.server_close()
        server=start_web()
        recovered=request('state',{},'Party '+token)
        assert recovered['phase']=='lobby' and recovered['room']==s['room']
        request('auth/logout',{},expected=204)
        request('host',dict(command='state'),expected=403)
        print(f'{n} players · +{int(latency*1000)} ms REST · HTTPS/WSS OK · {time.monotonic()-start:.2f} s · peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.1f} MiB')
    finally:
        core.shutdown()
        core.server_close()
        server.shutdown()
        server.server_close()


if __name__=='__main__':
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with tempfile.TemporaryDirectory() as temp:
        cert,key=Path(temp)/'local.pem',Path(temp)/'local.key'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
            '-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost',
            '-out',str(cert),'-keyout',str(key)],check=True,capture_output=True)
        for size in (4,8,12,20):
            asyncio.run(play(size,18440+size,cert,key))
