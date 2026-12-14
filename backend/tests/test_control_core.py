"""Control lifecycle and concurrency tests. No Linux commands are executed."""
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from backend.core_v2.identity import IdentityService, ApiError
from backend.core_v2.control import ControlManager

class ControlTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.now=1000
        self.identity=IdentityService(Path(temp.name)/'test.sqlite',clock=lambda:self.now)
        self.identity.bootstrap('owner-test-1234','admin-test-1234')
        self.control=ControlManager(self.identity)
        self.o=self.login('owner'); self.a=self.login('admin')
    def login(self, account, **extra):
        return self.identity.login({'account':account,'password':account+'-test-1234','device_label':'Test',**extra})
    def token(self, role='o'): return getattr(self,role)['access_token']
    def generation(self, role='o'):
        return self.control.acquire(self.token(role))['controller']['generation']
    def error(self, code, fn, *args):
        with self.assertRaises(ApiError) as err: fn(*args)
        self.assertEqual(err.exception.code,code)
    def test_login_does_not_acquire(self):
        self.assertIsNone(self.control.status(self.token())['controller'])
    def test_admin_can_acquire(self):
        self.generation('a'); self.assertTrue(self.control.status(self.token('a'))['in_control'])
        self.assertFalse(self.control.status(self.token())['in_control'])
    def test_owner_preempts_admin(self):
        a=self.generation('a'); o=self.generation(); self.assertGreater(o,a)
        self.assertFalse(self.control.status(self.token('a'))['in_control'])
    def test_admin_cannot_preempt_owner(self):
        g=self.generation(); self.error('CONTROL_BUSY',self.control.acquire,self.token('a'))
        self.assertEqual(self.control.status(self.token())['controller']['generation'],g)
    def test_repeat_acquire_same_generation(self):
        self.assertEqual(self.generation(),self.generation())
    def test_holder_releases(self):
        g=self.generation(); self.control.release(self.token(),{'generation':g})
        self.assertIsNone(self.control.status(self.token())['controller'])
    def test_other_cannot_release(self):
        g=self.generation(); self.error('STALE_CONTROL',self.control.release,self.token('a'),{'generation':g})
    def test_stale_generation_after_reacquire(self):
        g=self.generation(); self.control.release(self.token(),{'generation':g}); self.assertGreater(self.generation(),g)
        self.error('STALE_CONTROL',self.control.heartbeat,self.token(),{'generation':g})
    def test_timeout(self):
        g=self.generation(); self.now+=30
        self.error('STALE_CONTROL',self.control.heartbeat,self.token(),{'generation':g})
        self.assertIsNone(self.control.status(self.token())['controller']); self.assertGreater(self.generation('a'),g)
    def test_heartbeat_renews(self):
        g=self.generation(); self.now+=10
        self.assertEqual(self.control.heartbeat(self.token(),{'generation':g})['controller']['deadline'],1040)
        self.now=1031; self.assertTrue(self.control.status(self.token())['in_control'])
    def test_logout_releases(self):
        self.generation(); self.identity.logout(self.token()); self.assertIsNone(self.control.status(self.token('a'))['controller'])
        self.error('UNAUTHENTICATED',self.control.acquire,self.token())
    def test_switch_releases(self):
        self.generation(); r=self.login('owner',replace_session_id=self.o['session_id'])
        self.assertIsNone(self.control.status(r['access_token'])['controller']); self.error('UNAUTHENTICATED',self.control.acquire,self.token())
    def test_session_expiry_caps_lease(self):
        self.now=self.o['expires_at']-2; g=self.generation()
        self.assertEqual(self.control.status(self.token())['controller']['deadline'],self.o['expires_at'])
        self.now+=2; self.error('UNAUTHENTICATED',self.control.heartbeat,self.token(),{'generation':g})
    def test_restart_releases(self):
        g=self.generation(); self.control.reset_on_startup(); self.assertIsNone(self.control.status(self.token())['controller']); self.assertGreater(self.generation(),g)
    def test_invalid_payload(self):
        self.generation()
        for data in ({}, {'generation':True}, {'generation':-1}, {'generation':2**64}, {'generation':'1'}, {'generation':1,'extra':1}):
            self.error('INVALID_GENERATION',self.control.heartbeat,self.token(),data)
    def test_unauthenticated(self):
        self.error('UNAUTHENTICATED',self.control.acquire,None); self.error('UNAUTHENTICATED',self.control.status,None)
    def test_concurrent_owner_admin_acquire(self):
        def attempt(role):
            try: return self.control.acquire(self.token(role))
            except ApiError as exc: return exc.code
        with ThreadPoolExecutor(2) as pool: results=list(pool.map(attempt,['o','a']))
        self.assertIsInstance(results[0],dict)
        self.assertTrue(self.control.status(self.token())['in_control'])
        with self.identity.transaction() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM control_leases WHERE ended_at IS NULL').fetchone()[0],1)
    def test_audit_no_token(self):
        self.generation('a'); self.generation(); self.control.release(self.token(),{'generation':self.generation()})
        events=self.identity.audit_history(self.token()); kinds={e['event_type'] for e in events}
        self.assertTrue({'CONTROL_ACQUIRED','CONTROL_PREEMPTED','CONTROL_RELEASED'}<=kinds)
        self.assertNotIn(self.token(),str(events))
