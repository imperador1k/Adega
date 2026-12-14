import importlib.util
import tempfile
import unittest
from pathlib import Path
from backend.core_v2.identity import IdentityService, SESSION_TTL
from backend.core_v2.server import create_app

@unittest.skipUnless(importlib.util.find_spec('flask'), 'Flask not installed; run with project venv')
class TrustedResumeHTTPTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.now=1800000000
        service=IdentityService(Path(tmp.name)/'test.sqlite',clock=lambda:self.now)
        service.bootstrap('owner-test-1234','admin-test-1234')
        self.client=create_app(service).test_client()
    def test_expired_session_resume_and_replay(self):
        result=self.client.post('/api/v2/auth/login',json={'account':'owner','password':'owner-test-1234','device_label':'Phone'}).get_json()
        self.assertTrue(self.client.get('/api/v2/health').get_json()['trusted_device_resume'])
        self.now+=SESSION_TTL
        payload={k:result[k] for k in ('session_id','access_token','device_id','device_credential')}
        renewed=self.client.post('/api/v2/auth/resume',json=payload)
        self.assertEqual(renewed.status_code,200)
        headers={'Authorization':'Bearer '+renewed.get_json()['access_token']}
        self.assertEqual(self.client.get('/api/v2/auth/me',headers=headers).status_code,200)
        self.assertEqual(self.client.post('/api/v2/auth/resume',json=payload).status_code,401)
        self.assertEqual(renewed.headers['Cache-Control'],'no-store')
    def test_invalid_request(self):
        self.assertEqual(self.client.post('/api/v2/auth/resume',json={}).status_code,400)
