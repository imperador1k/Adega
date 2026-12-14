"""Flask integration tests using its in-process HTTP test client."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from backend.core_v2.identity import IdentityService
from backend.core_v2.server import create_app

@unittest.skipUnless(importlib.util.find_spec('flask'), 'Flask not installed; run with project venv')
class ControlHTTPTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.now=1000
        identity=IdentityService(Path(temp.name)/'test.sqlite',clock=lambda:self.now)
        identity.bootstrap('owner-test-1234','admin-test-1234')
        self.client=create_app(identity).test_client()
        self.o=self.login('owner'); self.a=self.login('admin')
    def login(self, account):
        response=self.client.post('/api/v2/auth/login',json={'account':account,'password':account+'-test-1234','device_label':'HTTP test'})
        self.assertEqual(response.status_code,200)
        return {'Authorization':'Bearer '+response.get_json()['access_token']}
    def acquire(self, headers): return self.client.post('/api/v2/control/acquire',headers=headers)
    def test_health_and_status(self):
        self.assertEqual(self.client.get('/api/v2/health').get_json()['version'],'0.5-dev')
        response=self.client.get('/api/v2/status',headers=self.o)
        self.assertEqual(response.status_code,200); self.assertIsNone(response.get_json()['controller'])
        self.assertEqual(response.headers['Cache-Control'],'no-store')
    def test_owner_preemption_and_admin_denial(self):
        self.assertEqual(self.acquire(self.a).status_code,200)
        result=self.acquire(self.o); self.assertTrue(result.get_json()['in_control'])
        denied=self.acquire(self.a); self.assertEqual(denied.status_code,409); self.assertEqual(denied.get_json()['error']['code'],'CONTROL_BUSY')
    def test_heartbeat_release_and_stale(self):
        g=self.acquire(self.o).get_json()['controller']['generation']
        self.now+=10
        response=self.client.post('/api/v2/control/heartbeat',json={'generation':g},headers=self.o)
        self.assertEqual(response.status_code,200); self.assertEqual(response.get_json()['controller']['deadline'],1040)
        self.assertEqual(self.client.post('/api/v2/control/release',json={'generation':g},headers=self.o).status_code,200)
        self.assertEqual(self.client.post('/api/v2/control/heartbeat',json={'generation':g},headers=self.o).status_code,409)
    def test_auth_required_and_invalid_payload(self):
        self.assertEqual(self.acquire({}).status_code,401)
        self.assertEqual(self.client.get('/api/v2/status').status_code,401)
        self.assertEqual(self.client.post('/api/v2/control/release',json={'generation':True},headers=self.o).status_code,400)
    def test_logout_releases(self):
        self.acquire(self.o)
        self.assertEqual(self.client.post('/api/v2/auth/logout',headers=self.o).status_code,204)
        self.assertIsNone(self.client.get('/api/v2/status',headers=self.a).get_json()['controller'])
        self.assertEqual(self.acquire(self.o).status_code,401)
