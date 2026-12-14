"""Loopback WebSocket input transport. Same identity and lease checks as REST."""
import json
from http import HTTPStatus
from contextlib import contextmanager
from threading import Thread
from .identity import ApiError
from .remote import RemoteEngine
from .control import ControlManager

INPUT = frozenset({'pointer.move', 'pointer.click', 'pointer.scroll', 'keyboard.text', 'keyboard.key'})
PATH = '/api/v2/input'


def make_server(service, adapter, port=8767):
    from websockets.sync.server import serve
    from websockets.exceptions import ConnectionClosed
    engine = RemoteEngine(ControlManager(service), adapter)

    def authenticate(conn, request):
        if request.path != PATH:
            return conn.respond(HTTPStatus.NOT_FOUND, 'Not found')
        values = request.headers.get_all('Authorization')
        if len(values) != 1 or not values[0].startswith('Bearer '):
            return conn.respond(HTTPStatus.UNAUTHORIZED, 'Unauthorized')
        try:
            engine.control.status(values[0][7:])
        except ApiError:
            return conn.respond(HTTPStatus.UNAUTHORIZED, 'Unauthorized')

    def handler(conn):
        token = conn.request.headers['Authorization'][7:]
        last_id = 0
        try:
            while True:
                raw = conn.recv(timeout=45)
                try:
                    msg = json.loads(raw) if isinstance(raw, str) else None
                    if not isinstance(msg, dict) or set(msg) != {'id','generation','action','args'}:
                        raise ValueError()
                    rid = msg['id']
                    if type(rid) is not int or rid != last_id + 1 or rid > 2**53-1:
                        raise ValueError()
                except (ValueError, RecursionError):
                    conn.close(1008, 'Invalid input envelope')
                    return
                last_id = rid
                try:
                    if not isinstance(msg['action'], str) or msg['action'] not in INPUT:
                        raise ApiError(400, 'UNSUPPORTED_INPUT')
                    result = engine.execute(token, {k: msg[k] for k in ('generation','action','args')})
                    conn.send(json.dumps({'id':rid, 'status':200, 'result':result}))
                except ApiError as exc:
                    conn.send(json.dumps({'id':rid, 'status':exc.status, 'error':{'code':exc.code}}))
                    if exc.status in (401,403,409):
                        conn.close(1008, 'Control no longer valid')
                        return
        except TimeoutError:
            conn.close(1000, 'Idle')
        except ConnectionClosed:
            pass

    return serve(handler, '127.0.0.1', port, process_request=authenticate,
                 origins=[None], compression=None, max_size=8192, max_queue=4,
                 open_timeout=5, close_timeout=1, ping_interval=15, ping_timeout=10)


@contextmanager
def running_input(service, adapter, port=8767):
    with make_server(service, adapter, port) as server:
        thread = Thread(target=server.serve_forever, name='adega-ws', daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join(timeout=3)
