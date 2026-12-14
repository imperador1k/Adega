import tempfile
import unittest
import sqlite3
from contextlib import closing
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from backend.core_v2.identity import IdentityService, ApiError

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.now=1000; self.service=IdentityService(Path(self.temp.name)/'test.sqlite',clock=lambda:self.now)
        self.service.bootstrap('owner-test-1234','admin-test-1234')
    def login(self,account='owner',**extra):
        return self.service.login({'account':account,'password':account+'-test-1234','device_label':'Test',**extra})
    def error(self,code,func,*args):
        with self.assertRaises(ApiError) as ctx: func(*args)
        self.assertEqual(ctx.exception.code,code); return ctx.exception
    def test_owner_login(self):
        r=self.login(); self.assertEqual(self.service.me(r['access_token'])['role'],'OWNER')
    def test_admin_login(self): self.assertEqual(self.login('admin')['role'],'ADMIN')
    def test_wrong_password(self): self.error('INVALID_CREDENTIALS',self.login,'unknown')
    def test_missing_auth(self): self.error('UNAUTHENTICATED',self.service.me,None)
    def test_conflict_keeps_previous(self):
        r=self.login(); self.error('SESSION_ACTIVE',self.login); self.service.me(r['access_token'])
    def test_switch_revokes(self):
        r=self.login(); new=self.login(replace_session_id=r['session_id']); self.error('UNAUTHENTICATED',self.service.me,r['access_token']); self.service.me(new['access_token'])
    def test_stale_confirmation(self):
        r=self.login(); new=self.login(replace_session_id=r['session_id']);
        with self.assertRaises(ApiError) as ctx: self.login(replace_session_id=r['session_id'])
        self.assertEqual(ctx.exception.code,'SESSION_ACTIVE'); self.service.me(new['access_token'])
    def test_two_accounts(self):
        a=self.login(); b=self.login('admin'); self.service.me(a['access_token']); self.service.me(b['access_token'])
    def test_logout(self):
        r=self.login(); self.service.logout(r['access_token']); self.error('UNAUTHENTICATED',self.service.me,r['access_token'])
    def test_expiry(self):
        r=self.login(); self.now=r['expires_at']; self.error('UNAUTHENTICATED',self.service.me,r['access_token']); self.login()
    def test_audit_owner_only(self):
        o=self.login(); a=self.login('admin'); self.assertTrue(self.service.audit_history(o['access_token'])); self.error('FORBIDDEN',self.service.audit_history,a['access_token'])
    def test_verifiers_not_plaintext(self):
        r=self.login()
        with closing(sqlite3.connect(self.service.path)) as db:
            dump='\n'.join(db.iterdump())
        for secret in (r['access_token'],r['device_credential'],'owner-test-1234','admin-test-1234'): self.assertNotIn(secret,dump)
    def test_registered_device(self):
        r=self.login(); self.service.logout(r['access_token']); new=self.login(device_id=r['device_id'],device_credential=r['device_credential']); self.assertEqual(new['device_id'],r['device_id']); self.assertNotIn('device_credential',new)
    def test_device_credential_invalid(self):
        r=self.login(); self.service.logout(r['access_token']);
        with self.assertRaises(ApiError) as ctx: self.login(device_id=r['device_id'],device_credential='bad')
        self.assertEqual(ctx.exception.code,'INVALID_DEVICE')
    def test_concurrent_login(self):
        def attempt(_):
            try: return self.login()['role']
            except ApiError as exc: return exc.code
        with ThreadPoolExecutor(2) as pool: results=list(pool.map(attempt,range(2)))
        self.assertCountEqual(results,['OWNER','SESSION_ACTIVE'])
    def test_bootstrap_no_overwrite(self):
        with self.assertRaises(FileExistsError): self.service.bootstrap('owner-test-1234','admin-test-1234')
        self.login()


class ConnectionLifecycleTests(unittest.TestCase):
    """Assert explicit connection closure even when the OS permits unlinking open files."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.service = IdentityService(Path(temp.name) / 'lifecycle.sqlite')
        self.connections = []
        original_connect = sqlite3.connect

        class TrackedConnection(sqlite3.Connection):
            closed = False

            def close(self):
                super().close()
                self.closed = True

        def tracked_connect(*args, **kwargs):
            db = original_connect(*args, factory=TrackedConnection, **kwargs)
            self.connections.append(db)
            return db

        connection_patch = patch('backend.core_v2.identity.sqlite3.connect', side_effect=tracked_connect)
        connection_patch.start()
        self.addCleanup(connection_patch.stop)

    def assert_connections_closed(self):
        self.assertTrue(self.connections)
        self.assertTrue(all(db.closed for db in self.connections))

    def test_bootstrap_closes_connection(self):
        self.service.bootstrap('owner-test-1234', 'admin-test-1234')
        self.assert_connections_closed()
        self.service.path.unlink()

    def test_bootstrap_interrupt_closes_before_cleanup(self):
        with patch('backend.core_v2.identity.password_hash', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.service.bootstrap('owner-test-1234', 'admin-test-1234')
        self.assert_connections_closed()
        self.assertFalse(self.service.path.exists())

    def test_failed_transaction_closes_connection(self):
        self.service.bootstrap('owner-test-1234', 'admin-test-1234')
        with self.assertRaises(RuntimeError):
            with self.service.transaction() as db:
                raise RuntimeError('Simulated transaction failure')
        self.assert_connections_closed()
