import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from backend.core_v2.identity import IdentityService
from backend.core_v2.control import ControlManager
from backend.core_v2.ws_input import running_input

@unittest.skipUnless(importlib.util.find_spec('websockets'), 'websockets unavailable')
class InputSocketTests(unittest.TestCase):
    def setUp(self):
        from websockets.sync.client import connect
        self.connect = connect
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.identity = IdentityService(Path(t.name)/'test.sqlite')
        self.identity.bootstrap('owner-test-1234','admin-test-1234')
        self.control = ControlManager(self.identity)
        self.owner = self.login('owner'); self.admin = self.login('admin')
        self.g = self.control.acquire(self.owner)['controller']['generation']
        self.server = self.enterContext(running_input(self.identity,None,0))
        self.url = 'ws://127.0.0.1:%s/api/v2/input' % self.server.socket.getsockname()[1]
    def login(self, account):
        return self.identity.login({'account':account,'password':account+'-test-1234','device_label':'socket-test'})['access_token']
    def ws(self, token=None):
        return self.connect(self.url,additional_headers={'Authorization':'Bearer '+(self.owner if token is None else token)}, close_timeout=1)
    def send(self, ws, id=1, generation=None, action='pointer.move', args=None):
        ws.send(json.dumps({'id':id,'generation':self.g if generation is None else generation,'action':action,'args':{'dx':2,'dy':3} if args is None else args}))
        return json.loads(ws.recv(timeout=3))
    def test_ordered_actions(self):
        with self.ws() as ws:
            self.assertEqual(self.send(ws)['status'],200)
            self.assertEqual(self.send(ws,2,action='keyboard.text',args={'text':'Olá'})['result']['action'],'keyboard.text')
            self.assertEqual(self.send(ws,3,action='keyboard.key',args={'key':'Return'})['id'],3)
    def test_no_token(self):
        from websockets.exceptions import InvalidStatus
        with self.assertRaises(InvalidStatus): self.connect(self.url)
    def test_wrong_role(self):
        with self.ws(self.admin) as ws: self.assertEqual(self.send(ws)['error']['code'],'STALE_CONTROL')
    def test_revocation_existing_socket(self):
        with self.ws() as ws:
            self.identity.logout(self.owner)
            self.assertEqual(self.send(ws)['status'],401)
    def test_stale_generation(self):
        with self.ws() as ws: self.assertEqual(self.send(ws,generation=self.g+1)['status'],409)
    def test_noninput(self):
        with self.ws() as ws: self.assertEqual(self.send(ws,action='app.launch',args={'id':'spotify'})['status'],400)
    def test_bad_args(self):
        with self.ws() as ws: self.assertEqual(self.send(ws,args={'dx':900,'dy':1})['status'],400)
    def test_duplicate_id(self):
        from websockets.exceptions import ConnectionClosed
        with self.ws() as ws:
            self.send(ws)
            with self.assertRaises(ConnectionClosed): self.send(ws)
    def test_browser_origin(self):
        from websockets.exceptions import InvalidStatus
        with self.assertRaises(InvalidStatus): self.connect(self.url,origin='http://example.test',additional_headers={'Authorization':'Bearer '+self.owner})
