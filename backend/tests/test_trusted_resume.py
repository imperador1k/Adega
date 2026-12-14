import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from backend.core_v2.identity import IdentityService, ApiError, SESSION_TTL, RESUME_GRACE

class TrustedResumeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.now=1800000000
        self.service=IdentityService(Path(self.tmp.name)/'test.sqlite',clock=lambda:self.now)
        self.service.bootstrap('owner-test-1234','admin-test-1234')
        self.login=self.service.login({'account':'owner','password':'owner-test-1234','device_label':'Phone'})
    def payload(self,**changes):
        return {k:self.login[k] for k in ('session_id','access_token','device_id','device_credential')} | changes
    def denied(self, payload=None):
        with self.assertRaises(ApiError) as e: self.service.resume(self.payload() if payload is None else payload)
        self.assertEqual(e.exception.code,'RESUME_DENIED')
    def test_expired_session_renewed(self):
        self.now+=SESSION_TTL
        new=self.service.resume(self.payload())
        self.assertEqual(new['device_id'],self.login['device_id']); self.assertNotEqual(new['access_token'],self.login['access_token']); self.assertNotEqual(new['device_credential'],self.login['device_credential'])
        self.assertEqual(self.service.me(new['access_token'])['role'],'OWNER')
        self.denied()
    def test_active_session_not_rotated(self): self.denied()
    def test_wrong_device_secret(self):
        self.now+=SESSION_TTL; self.denied(self.payload(device_credential='incorrect'))
    def test_wrong_token(self):
        self.now+=SESSION_TTL; self.denied(self.payload(access_token='incorrect'))
    def test_logout_cannot_resume(self):
        self.service.logout(self.login['access_token']); self.now+=SESSION_TTL; self.denied()
    def test_switch_cannot_resume_even_after_new_expiry(self):
        self.service.login({'account':'owner','password':'owner-test-1234','device_label':'Tablet','replace_session_id':self.login['session_id']})
        self.now+=SESSION_TTL; self.denied()
    def test_older_expired_session_cannot_resume(self):
        self.now+=SESSION_TTL
        self.service.login({'account':'owner','password':'owner-test-1234','device_label':'Tablet'})
        self.now+=SESSION_TTL; self.denied()
    def test_grace_expires(self):
        self.now+=SESSION_TTL+RESUME_GRACE; self.denied()
    def test_concurrent_resume(self):
        self.now+=SESSION_TTL
        def attempt(_):
            try: self.service.resume(self.payload()); return True
            except ApiError: return False
        with ThreadPoolExecutor(max_workers=2) as pool: self.assertEqual(sum(pool.map(attempt, range(2))),1)
    def test_revoked_device(self):
        self.now+=SESSION_TTL
        with self.service.transaction() as db: db.execute('UPDATE devices SET revoked_at=? WHERE id=?',(self.now,self.login['device_id']))
        self.denied()
    def test_expired_by_watchdog(self):
        self.now+=SESSION_TTL
        with self.service.transaction() as db: self.service.expire(db,self.now)
        self.assertEqual(self.service.resume(self.payload())['role'],'OWNER')

if __name__=='__main__': unittest.main()
