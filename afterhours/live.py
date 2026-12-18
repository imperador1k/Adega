"""One bounded Werkzeug worker per connection. Only the initial player ticket is accepted."""
import json
import re
import socket
import time
from wsproto import WSConnection, ConnectionType
from wsproto.events import AcceptConnection, Request, Ping, Pong, CloseConnection, TextMessage
from wsproto.utilities import ProtocolError


def serve(engine,request):
    sock=request.environ['werkzeug.socket']
    ws=WSConnection(ConnectionType.SERVER)
    deadline=time.monotonic()+4
    last=None
    key=None
    ping=None
    confirmed=True
    try:
        sock.settimeout(1)
        headers=[(k.lower().encode('ascii'),v.encode('latin1')) for k,v in request.headers.items()]
        ws.initiate_upgrade_connection(headers,request.path)
        if not isinstance(next(ws.events()),Request):
            return
        sock.sendall(ws.send(AcceptConnection()))
        while True:
            now=time.monotonic()
            if now>=deadline:
                if not key or ping:
                    break
                ping=b'adega'
                sock.sendall(ws.send(Ping(payload=ping)))
                deadline=now+12
            if key:
                with engine.lock:
                    engine.tick()
                    i=engine.player(key)
                    r=engine.r
                    phase=r["phase"]
                    if confirmed:
                        engine.seen_at[r['players'][i]['key']]=engine.now()
                        confirmed=False
                    version=(r['step'],len(r['players']),i in r.get('answers',{}))
                    payload=engine.view(i) if last!=version else None
                if payload:
                    sock.sendall(ws.send(TextMessage(data=json.dumps(payload))))
                    last=version
            sock.settimeout(.45 if key and last and phase in ("lobby","paused","podium") else .22)
            try:
                block=sock.recv(512)
            except TimeoutError:
                continue
            if not block:
                return
            sock.settimeout(1)
            ws.receive_data(block)
            for ev in ws.events():
                if isinstance(ev,CloseConnection):
                    sock.sendall(ws.send(ev.response()))
                    return
                if isinstance(ev,Ping):
                    sock.sendall(ws.send(ev.response()))
                elif isinstance(ev,Pong) and ping and ev.payload==ping:
                    deadline=time.monotonic()+20
                    confirmed=True
                    ping=None
                elif not key and isinstance(ev,TextMessage) and ev.message_finished and re.fullmatch('[a-zA-Z0-9_-]{43}',ev.data):
                    key=ev.data
                    deadline=time.monotonic()+20
                else:
                    return
        sock.sendall(ws.send(CloseConnection(code=1008)))
    except (OSError,ProtocolError,PermissionError,ValueError,StopIteration):
        pass
    finally:
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
