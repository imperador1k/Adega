"""Optional transport mounted inside Remote Web, after its existing HTTPS guards."""
import json
import re
import threading
import time
from collections import OrderedDict, deque

from flask import request, send_from_directory, Response
from .live import serve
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

    @app.get('/api/party/catalog')
    def catalog():
        return dict(games=TITLES,avatars=AVATARS,levels=LEVELS,
                    categories=sorted({c['category'] for c in e.cards}))

    @app.get('/api/party/screen')
    def screen():
        if request.remote_addr!=address:
            return {},403
        with e.lock:
            e.tick()
            return e.view(screen=True)

    @app.post('/api/party/<op>')
    def party(op):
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
                if op=='host':
                    cmd=data.get('command')
                    if cmd=='create':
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
                            if cmd=='close':
                                e.r=None
                                e.save()
                            else:
                                check(cmd in ('next','skip','accept'))
                                check(cmd!='accept' or r['phase']=='judge')
                                check(cmd!='skip' or r['phase'] not in ('lobby','result','podium'))
                                e.advance(cmd=='accept',cmd=='skip')
                    return e.view(screen=True)
                if op=='join':
                    token=e.join(data)
                    return dict(token=token,state=e.view(e.player(token)))
                check(op in ('state','answer'))
                key=request.headers.get('Authorization','')
                if not re.fullmatch('Party [A-Za-z0-9_-]{43}',key):
                    raise PermissionError
                i=e.player(key[6:])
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
