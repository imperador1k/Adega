import tempfile
import unittest
import threading
from pathlib import Path
from backend.core_v2.identity import IdentityService
from backend.core_v2.control import ControlManager
from backend.core_v2.watchdog import LeaseWatchdog
from backend.core_v2.remote import RemoteEngine
from unittest.mock import Mock

class WatchdogTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.now=1000
        self.identity=IdentityService(Path(tmp.name)/'test.sqlite',clock=lambda:self.now)
        self.identity.bootstrap('owner-test-1234','admin-test-1234')
        self.control=ControlManager(self.identity)
        self.token=self.identity.login({'account':'owner','password':'owner-test-1234','device_label':'test'})['access_token']
        self.gen=self.control.acquire(self.token)['controller']['generation']
    def active_count(self):
        with self.identity.transaction() as db: return db.execute('SELECT COUNT(*) FROM control_leases WHERE ended_at IS NULL').fetchone()[0]
    def test_sweep_persists_timeout(self):
        self.now+=30; LeaseWatchdog(self.control).sweep(); self.assertEqual(self.active_count(),0)
    def test_heartbeat_preserves_lease(self):
        self.now+=10; self.control.heartbeat(self.token,{'generation':self.gen}); self.now+=20
        LeaseWatchdog(self.control).sweep(); self.assertEqual(self.active_count(),1)
    def test_periodic_sweep(self):
        self.now+=30; w=LeaseWatchdog(self.control,interval=.01); event=threading.Event(); original=w.sweep
        def tick(): original(); event.set()
        w.sweep=tick
        w.start()
        try: self.assertTrue(event.wait(3)); self.assertEqual(self.active_count(),0)
        finally: w.close()
        self.assertFalse(w.thread.is_alive())
    def test_real_dispatch_receipt(self):
        adapter=Mock(); adapter.mode='linux-pilot'; adapter.dispatch.return_value='dispatched'
        result=RemoteEngine(self.control,adapter).execute(self.token,{'generation':self.gen,'action':'pointer.move','args':{'dx':1,'dy':2}})
        self.assertTrue(result['executed']); self.assertEqual(result['mode'],'linux-pilot')
    def test_launch_receipt_not_verified(self):
        adapter=Mock(); adapter.mode='linux-pilot'; adapter.dispatch.return_value='launched'
        result=RemoteEngine(self.control,adapter).execute(self.token,{'generation':self.gen,'action':'app.launch','args':{'id':'spotify'}})
        self.assertFalse(result['executed']); self.assertEqual(result['dispatch'],'launched')
