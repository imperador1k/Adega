import json, tempfile, unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from backend.core_v2.identity import IdentityService, ApiError
from backend.core_v2.control import ControlManager, enable_guest_remote
from backend.core_v2.remote import RemoteEngine
from backend.core_v2.social import SocialService
from backend.core_v2.ws_input import running_input

class Adapter:
    mode = 'linux-pilot'
    def __init__(self): self.calls = []
    def dispatch(self, action, args): self.calls.append((action,args)); return 'dispatched'

class GuestRemoteTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.now=1800000000
        self.identity=IdentityService(Path(t.name)/'db',clock=lambda:self.now)
        self.identity.bootstrap('owner-test-1234','admin-test-1234')
        enable_guest_remote(self.identity)
        self.owner,self.admin=[self.identity.login({'account':a,'password':a+'-test-1234','device_label':'test'})['access_token'] for a in ('owner','admin')]
        self.adapter=Adapter(); self.control=ControlManager(self.identity); self.social=SocialService(self.identity,self.adapter); self.engine=RemoteEngine(self.control,self.adapter)
        self.gid=self.social.start(self.owner,{'title':'test'})['gathering']['id']
        self.guest,self.target=self.new_guest('Guest')
    def host(self,action,**kw): return self.social.host_action(self.owner,{'gathering_id':self.gid,'action':action,**kw})
    def new_guest(self,name):
        req=self.social.request_access({'display_name':name}); self.host('approve',target_id=req['request_id']); token=self.social.redeem(req)['access_token']; target=next(g['id'] for g in self.social.snapshot(self.owner)['guests'] if g['display_name']==name); return token,target
    def grant(self,enabled=True,target=None): return self.host('permission',target_id=target or self.target,permission='REMOTE_CONTROL',enabled=enabled)
    def lease(self,token=None): return self.control.acquire(token or self.guest)['controller']['generation']
    def send(self,g,token=None,action='pointer.move',args=None): return self.engine.execute(token or self.guest,{'generation':g,'action':action,'args':{'dx':1,'dy':2} if args is None else args})
    def error(self,code,fn,*args,**kw):
        with self.assertRaises(ApiError) as e: fn(*args,**kw)
        self.assertEqual(e.exception.code,code)
    def test_default_deny(self): self.error('FORBIDDEN',self.control.acquire,self.guest)
    def test_grant_and_dispatch(self):
        self.grant(); g=self.lease(); self.assertTrue(self.send(g)['executed']); self.assertTrue(self.send(g,action='keyboard.text',args={'text':'Olá'})['executed']); self.assertIn('REMOTE_CONTROL',self.social.snapshot(self.guest)['permissions'])
    def test_revoke_immediate(self):
        self.grant(); g=self.lease(); self.grant(False); self.error('FORBIDDEN',self.send,g); self.assertIsNone(self.control.status(self.owner)['controller']); self.grant(); self.assertGreater(self.lease(),g)
    def test_owner_preempt(self):
        self.grant(); g=self.lease(); self.lease(self.owner); self.error('STALE_CONTROL',self.send,g); self.error('CONTROL_BUSY',self.lease)
    def test_admin_preempt(self):
        self.grant(); self.lease(); self.lease(self.admin); self.error('CONTROL_BUSY',self.lease); self.lease(self.owner); self.error('CONTROL_BUSY',self.lease,self.admin)
    def test_guests_exclusive(self):
        self.grant(); other,target=self.new_guest('Other'); self.grant(target=target); g=self.lease(); self.error('CONTROL_BUSY',self.lease,other); self.error('STALE_CONTROL',self.send,g,other)
    def test_release(self):
        self.grant(); g=self.lease(); self.control.release(self.guest,{'generation':g}); self.error('STALE_CONTROL',self.send,g)
    def test_expiry(self):
        self.grant(); g=self.lease(); self.now+=30; self.error('STALE_CONTROL',self.send,g); self.assertIsNone(self.control.status(self.owner)['controller'])
    def test_heartbeat(self):
        self.grant(); g=self.lease(); self.now+=10; self.assertEqual(self.control.heartbeat(self.guest,{'generation':g})['controller']['deadline'],self.now+30)
    def test_gathering_end(self):
        self.grant(); g=self.lease(); self.host('end'); self.error('UNAUTHENTICATED',self.send,g); self.assertIsNone(self.control.status(self.owner)['controller'])
    def test_guest_revocation(self):
        self.grant(); g=self.lease(); self.host('revoke',target_id=self.target); self.error('UNAUTHENTICATED',self.send,g)
    def test_scope(self):
        self.grant(); g=self.lease(); self.error('FORBIDDEN',self.send,g,action='app.launch',args={'id':'steam'}); self.error('FORBIDDEN',self.send,g,action='audio.volume',args={'delta':5}); self.error('UNAUTHENTICATED',self.identity.me,self.guest); self.error('UNAUTHENTICATED',self.social.start,self.guest,{'title':'x'})
    def test_guest_cannot_grant(self): self.error('UNAUTHENTICATED',self.social.host_action,self.guest,{'gathering_id':self.gid,'action':'permission','permission':'REMOTE_CONTROL','target_id':self.target,'enabled':True})
    def test_disabled_feature(self):
        self.grant(); self.identity.guest_remote_enabled=False; self.error('UNAUTHENTICATED',self.control.acquire,self.guest)
    def test_schema_idempotent(self):
        self.grant(); enable_guest_remote(self.identity); self.assertTrue(self.lease())
    def test_concurrent_acquisition(self):
        self.grant(); other,target=self.new_guest('Other'); self.grant(target=target)
        def attempt(token):
            try: self.lease(token); return True
            except ApiError as e: self.assertEqual(e.code,'CONTROL_BUSY'); return False
        with ThreadPoolExecutor(max_workers=2) as pool: self.assertEqual(sum(pool.map(attempt,[self.guest,other])),1)
    def test_ws_revocation(self):
        from websockets.sync.client import connect
        self.grant(); g=self.lease()
        with running_input(self.identity,self.adapter,0) as server:
            url='ws://127.0.0.1:%s/api/v2/input'%server.socket.getsockname()[1]
            with connect(url,additional_headers={'Authorization':'Bearer '+self.guest}) as ws:
                def send(i):
                    ws.send(json.dumps({'id':i,'generation':g,'action':'pointer.move','args':{'dx':1,'dy':1}})); return json.loads(ws.recv(timeout=3))
                self.assertEqual(send(1)['status'],200); self.grant(False); self.assertEqual(send(2)['status'],403); self.assertEqual(len(self.adapter.calls),1)
if __name__=='__main__': unittest.main()
