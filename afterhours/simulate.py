"""Loopback-only integration rehearsal. Uses an ephemeral CA and a stub Core identity."""
import asyncio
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
    origin=f'https://localhost:{port}'
    context=ssl.create_default_context(cafile=str(cert))

    def core(path,method,body,token):
        assert path=='auth/me' and token=='Bearer fixture'
        return 200,b'{"account_id":1,"role":"OWNER"}'

    app=create_app('localhost',port,core,':memory:','127.0.0.1')
    server=make_server('127.0.0.1',port,app,threaded=True,ssl_context=(str(cert),str(key)))
    threading.Thread(target=server.serve_forever,daemon=True).start()

    def request(op,data,auth='Bearer fixture',ip='127.0.0.1'):
        conn=http.client.HTTPSConnection('localhost',port,context=context,timeout=8,source_address=(ip,0))
        try:
            conn.request('POST','/api/party/'+op,json.dumps(data),headers={
                'Origin':origin,'Content-Type':'application/json','Authorization':auth})
            response=conn.getresponse()
            assert response.status==200,response.status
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
        s=request('host',dict(command='create',rounds=1,category='Portugal'))
        pairs=await asyncio.gather(*(join(i) for i in range(n)))
        s=next_phase(s)
        await asyncio.gather(*(send(pair) for pair in pairs))
        ws,k=pairs[0]
        await ws.close()
        pairs[0]=(await stream(k),k)
        assert (await wait(pairs[0][0],'answer'))['submitted']
        s=next_phase(s)
        for ws,k in pairs:
            assert len((await wait(ws,'result'))['ranking'])==n
        next_phase(s)
        for ws,k in pairs:
            await wait(ws,'podium')
            await ws.close()
        print(f'{n} players · HTTPS/WSS OK · {time.monotonic()-start:.2f} s · peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:.1f} MiB')
    finally:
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
