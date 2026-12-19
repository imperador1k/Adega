"""Optional transport mounted inside Remote Web, after its existing HTTPS guards."""
import json
import socket
import os
from pathlib import Path
import hashlib
import secrets
import re
import threading
import time
from collections import OrderedDict, deque

from flask import request, send_from_directory, Response
from .live import serve
from .guide import guides
from .catalog import TITLES, AVATARS, ROOT, LEVELS, check
from .engine import Engine, digest


class Upgraded(Response):
    # Werkzeug must not write a second HTTP response after the WebSocket closes.
    def __call__(self,environ,start_response):
        if 'werkzeug.socket' in environ:
            raise ConnectionAbortedError
        return super().__call__(environ,start_response)


def mount(app,origin,forward,path,address):
    e=Engine(path)
    display_until=0
    limits=OrderedDict()
    sockets=threading.BoundedSemaphore(32)

    def limit(bucket,maximum):
        now=time.monotonic()
        ident=(request.remote_addr,bucket)
        with e.lock:
            q=limits.setdefault(ident,deque())
            while q and now-q[0]>60:
                q.popleft()
            if len(q)>=maximum:
                return False
            q.append(now)
            limits.move_to_end(ident)
            if len(limits)>2048:
                limits.popitem(False)
        return True

    @app.get('/after/')
    @app.get('/after/<file>')
    def after(file='index.html'):
        if file=='index.html':
            html=(ROOT/'static'/file).read_text()
            for asset in ('play.js','party.css'):
                version=hashlib.sha256((ROOT/'static'/asset).read_bytes()).hexdigest()[:16]
                html=html.replace('/after/'+asset,'/after/'+asset+'?v='+version)
            return Response(html,mimetype='text/html')
        return send_from_directory(ROOT/'static',file)

    def owner():
        token=request.headers.get('Authorization','')
        if not re.fullmatch('Bearer [a-zA-Z0-9_-]{1,128}',token):
            raise PermissionError
        status,body=forward('auth/me','GET',None,token)
        if status!=200:
            raise PermissionError
        me=json.loads(body)
        if me.get('role')!='OWNER' or me.get('account_id') is None:
            raise PermissionError
        return digest('owner:'+str(me['account_id']))

    @app.post('/api/party/updates')
    def updates():
        if not limit('updates',30):return {},429
        try:
            owner()
        except PermissionError:
            return {},403
        data=request.get_json(silent=True)
        allowed=('check','status','install','defer','beta','stable','manual','download','auto','rollback','fetch')
        if type(data)!=dict or set(data)-{'action','candidate'} or data.get('action') not in allowed:
            return {},400
        if not isinstance(data.get('candidate',''),str) or not re.fullmatch('(?:[a-f0-9]{64})?',data.get('candidate','')):
            return {},400
        try:
            with socket.socket(socket.AF_UNIX) as c:
                c.settimeout(2)
                c.connect('/opt/adega-update/runtime/updates.sock')
                c.sendall(json.dumps(data).encode())
                return json.loads(c.makefile('rb').readline(32768))
        except (OSError,ValueError):
            return {'message':'O atualizador está ocupado ou indisponível.'},503

    @app.get('/api/party/catalog')
    def catalog():
        return dict(protocol=8,guides=guides(e.cards),games=TITLES,avatars=AVATARS,levels=LEVELS,
                    categories=sorted({c['category'] for c in e.cards}))

    # TV proposals have no authority. Only the authenticated owner can execute
    # the exact proposal once, against the same phase, within 45 seconds.
    pending = None

    def phase_id():
        return (e.r['id'], e.r['step']) if e.r else (None, None)

    def panel():
        nonlocal pending
        if pending and (pending['until'] <= time.monotonic() or pending['phase'] != phase_id()):
            pending = None
        state = e.view(screen=True)
        state["display"]=time.monotonic()<display_until
        if pending:
            state.update(proposal=pending['id'], proposalData=pending['data'])
        return state

    @app.get('/api/party/screen')
    def screen():
        nonlocal display_until
        if not address or request.remote_addr!=address:
            return {},403
        with e.lock:
            e.tick()
            if request.headers.get("X-Adega-Display")=="tv":
                display_until=time.monotonic()+5
            state = panel()
            if state['phase']=='idle':
                state.update(catalog())
            return state

    @app.post('/api/party/<op>')
    def party(op):
        nonlocal pending
        if not limit('join' if op=='join' else 'host' if op=='host' else 'play',
                     12 if op=='join' else 90 if op=='host' else 180):
            return {'message':'Aguarda antes de repetir.'},429
        try:
            data=request.get_json(silent=True)
            check(type(data) is dict)
            host=owner() if op=='host' else None
            with e.lock:
                e.tick()
                r=e.r
                if op=='tv':
                    if request.remote_addr != address or address is None:
                        raise PermissionError
                    panel()
                    check(not pending, 'Já há um pedido na televisão.')
                    cmd=data.get('command')
                    check((data.get('room'),data.get('step')) == phase_id())
                    if r:
                        check(cmd in ('next','accept','skip','close','pause','resume','replay'))
                        check(set(data)=={'command','room','step'})
                    else:
                        check(cmd=='create' and set(data)=={'command','game','rounds','difficulty','category','teams'})
                        check(data['game'] in TITLES and type(data['teams']) is bool)
                        check(type(data['rounds']) is int and 1<=data['rounds']<=30)
                        check(data['difficulty'] in ('Todas','Fácil','Médio','Difícil'))
                        check(data['category'] in ['Todas',*catalog()['categories']])
                        check(any(e.accept(c,dict(data,level=0)) for c in e.cards),'Sem conteúdos. Escolhe Todas.')
                    pending=dict(phase=phase_id(),until=time.monotonic()+45,id=secrets.token_hex(12),data=data)
                    return panel()
                if op=='host':
                    if r and r['host']!=host:
                        raise PermissionError
                    panel()
                    cmd=data.get('command')
                    if cmd in ('approve','reject'):
                        check(pending and pending['id']==data.get('proposal'),'Pedido expirado.')
                        data=pending['data']
                        pending=None
                        if cmd=='reject':
                            return panel()
                        cmd=data['command']
                    if cmd=='create':
                        if Path('/opt/adega-update/runtime/maintenance').exists():
                            return {'message':'Atualização em curso. Aguarda antes de abrir a sala.'},503
                        e.create(host,data)
                    else:
                        if r and r['host']!=host:
                            raise PermissionError
                        if cmd=='history':
                            return e.season(data.get('group'))
                        if cmd=='question':
                            e.question(data)
                            return {'saved':True}
                        if cmd!='state':
                            check(r and data.get('room')==r['id'] and data.get('step')==r['step'],'A sala mudou. Atualiza o estado.')
                            if cmd in ('remove','pause','resume','replay'):
                                e.manage(cmd,data)
                            elif cmd=='close':
                                e.r=None
                                e.save()
                            else:
                                check(cmd in ('next','skip','accept'))
                                check(cmd!='accept' or r['phase']=='judge')
                                check(cmd!='skip' or r['phase'] not in ('lobby','result','podium'))
                                e.advance(cmd=='accept',cmd=='skip')
                    return panel()
                if op=='join':
                    token=e.join(data)
                    return dict(token=token,state=e.view(e.player(token)))
                check(op in ('state','answer'))
                key=request.headers.get('Authorization','')
                if not re.fullmatch('Party [A-Za-z0-9_-]{43}',key):
                    raise PermissionError
                i=e.player(key[6:])
                e.seen_at[digest(key[6:])]=e.now()
                if op=='answer':
                    e.submit(i,data)
                return e.view(i)
        except PermissionError:
            return {'message':'Sessão inválida ou sem autorização.'},403
        except (ValueError,TypeError,KeyError,RecursionError) as err:
            return {'message':str(err) if type(err) is ValueError else 'Pedido inválido.'},400

    @app.route('/api/party/live',websocket=True)
    def live():
        if request.headers.get('Origin')!=origin or not limit('live',30) or not sockets.acquire(False):
            return {},403
        try:
            serve(e,request)
        finally:
            sockets.release()
        return Upgraded()
    return e
