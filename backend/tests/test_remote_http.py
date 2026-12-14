"""In-process Flask tests (require Flask)."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from backend.core_v2.identity import IdentityService
from backend.core_v2.server import create_app

@unittest.skipUnless(importlib.util.find_spec('flask'),'Flask not installed; use project venv')
class RemoteHTTPTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        identity=IdentityService(Path(temp.name)/'test.sqlite',clock=lambda:1000)
        identity.bootstrap('owner-test-1234','admin-test-1234')
        self.client=create_app(identity).test_client()
        self.o=self.login('owner'); self.a=self.login('admin')
    def login(self, account):
        r=self.client.post('/api/v2/auth/login',json={'account':account,'password':account+'-test-1234','device_label':'HTTP test'})
        self.assertEqual(r.status_code,200); return {'Authorization':'Bearer '+r.get_json()['access_token']}
    def acquire(self, headers): return self.client.post('/api/v2/control/acquire',headers=headers).get_json()['controller']['generation']
    def action(self, headers, gen, args=None):
        return self.client.post('/api/v2/actions',headers=headers,json={'generation':gen,'action':'pointer.move','args':{'dx':12,'dy':-3} if args is None else args})
    def test_preview_response(self):
        r=self.action(self.o,self.acquire(self.o)); self.assertEqual(r.status_code,200); self.assertFalse(r.get_json()['executed']); self.assertEqual(r.get_json()['mode'],'simulation')
    def test_wrong_controller(self):
        g=self.acquire(self.o); self.assertEqual(self.action(self.a,g).status_code,409)
    def test_invalid_payload(self):
        self.assertEqual(self.action(self.o,self.acquire(self.o),{'dx':True,'dy':0}).status_code,400)
    def test_missing_auth(self): self.assertEqual(self.action({},1).status_code,401)
