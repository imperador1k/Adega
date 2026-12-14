import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from backend.core_v2.identity import IdentityService, ApiError
from backend.core_v2.social import SocialService, REQUEST_TTL, GUEST_TTL
from backend.core_v2.control import ControlManager
from backend.core_v2.remote import RemoteEngine

class SocialTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.now=1800000000
        self.identity=IdentityService(Path(tmp.name)/'test.sqlite',clock=lambda:self.now)
        self.identity.bootstrap('owner-test-1234','admin-test-1234')
        self.owner=self.login('owner'); self.admin=self.login('admin')
        self.social=SocialService(self.identity)
        self.gid=self.social.start(self.owner,{'title':'Jantar'})['gathering']['id']
    def login(self, account):
        return self.identity.login({'account':account,'password':account+'-test-1234','device_label':'Test'})['access_token']
    def error(self, code, fn, *args, **kwargs):
        with self.assertRaises(ApiError) as e: fn(*args, **kwargs)
        self.assertEqual(e.exception.code,code)
    def host(self,action,**kw): return self.social.host_action(self.owner,{'gathering_id':self.gid,'action':action,**kw})
    def request(self,name='Guest'): return self.social.request_access({'display_name':name})
    def guest(self,name='Guest'):
        req=self.request(name); self.host('approve',target_id=req['request_id']); return self.social.redeem(req)['access_token']
    def music(self,token,action,**kw): return self.social.music(token,{'gathering_id':self.gid,'action':action,**kw})
    def test_one_gathering(self): self.error('GATHERING_ACTIVE',self.social.start,self.admin,{'title':'Other'})
    def test_approval_and_single_redemption(self):
        r=self.request(); self.assertEqual(self.social.redeem(r)['state'],'PENDING'); self.host('approve',target_id=r['request_id']); result=self.social.redeem(r); self.assertIn('access_token',result); self.assertNotIn('access_token',self.social.redeem(r))
    def test_secret_required(self):
        r=self.request(); self.host('approve',target_id=r['request_id']); self.error('INVALID_GUEST_REQUEST',self.social.redeem,r|{'handle':'bad'})
    def test_reject(self):
        r=self.request(); self.host('reject',target_id=r['request_id']); self.assertEqual(self.social.redeem(r)['state'],'REJECTED')
    def test_request_expiry(self):
        r=self.request(); self.host('approve',target_id=r['request_id']); self.now+=REQUEST_TTL; self.assertEqual(self.social.redeem(r)['state'],'EXPIRED')
    def test_guest_no_permanent_auth_or_control(self):
        token=self.guest(); self.error('UNAUTHENTICATED',self.identity.me,token); self.error('UNAUTHENTICATED',ControlManager(self.identity).acquire,token); self.error('UNAUTHENTICATED',self.social.start,token,{'title':'other'}); self.error('UNAUTHENTICATED',self.social.host_action,token,{'gathering_id':self.gid,'action':'end'})
    def test_guest_no_remote_action(self):
        token=self.guest(); control=ControlManager(self.identity); gen=control.acquire(self.owner)['controller']['generation']; self.error('UNAUTHENTICATED',RemoteEngine(control).execute,token,{'generation':gen,'action':'pointer.move','args':{'dx':1,'dy':1}})
    def test_guest_visibility(self):
        token=self.guest(); self.request('Other'); view=self.social.snapshot(token); self.assertEqual(view['guests'],[]); self.assertEqual(view['requests'],[]); self.assertEqual(len(self.social.snapshot(self.owner)['guests']),1)
    def test_party_manual(self):
        token=self.guest(); self.error('PARTY_DISABLED',self.music,token,'suggest',title='Song'); self.host('party',enabled=True); self.music(token,'suggest',title='Song'); self.host('party',enabled=False); self.error('PARTY_DISABLED',self.music,token,'suggest',title='Other')
    def test_suggest_vote_and_dedup(self):
        self.host('party',enabled=True); token=self.guest(); m=self.music(token,'suggest',title='Song',artist='Artist')['music'][0]; self.error('MUSIC_DUPLICATE',self.music,self.owner,'suggest',title='song',artist='artist'); self.music(token,'vote',target_id=m['id']); self.music(token,'vote',target_id=m['id']); result=self.music(self.owner,'vote',target_id=m['id'])['music'][0]; self.assertEqual(result['votes'],2); self.assertEqual(result['voted'],1)
    def test_permission_enforced(self):
        token=self.guest(); self.host('party',enabled=True)
        with self.identity.transaction() as db: db.execute("DELETE FROM guest_permissions WHERE permission='SUGGEST_MUSIC'")
        self.error('FORBIDDEN',self.music,token,'suggest',title='Song')
    def test_end_revokes_guests_not_owner_control(self):
        token=self.guest(); r=self.request(); self.host('approve',target_id=r['request_id']); control=ControlManager(self.identity); control.acquire(self.owner); self.host('end'); self.error('UNAUTHENTICATED',self.social.snapshot,token); self.assertEqual(self.social.redeem(r)['state'],'INVALIDATED'); self.assertTrue(control.status(self.owner)['in_control'])
    def test_revoke(self):
        token=self.guest(); target=self.social.snapshot(self.owner)['guests'][0]['id']; self.host('revoke',target_id=target); self.error('UNAUTHENTICATED',self.social.snapshot,token)
    def test_guest_logout(self):
        token=self.guest(); self.social.guest_logout(token); self.error('UNAUTHENTICATED',self.social.snapshot,token); self.error('FORBIDDEN',self.social.guest_logout,self.owner)
    def test_guest_expiry(self):
        token=self.guest(); self.now+=GUEST_TTL; self.error('UNAUTHENTICATED',self.social.snapshot,token)
    def test_old_gathering_id_cannot_affect_new(self):
        self.host('end'); self.social.start(self.admin,{'title':'New'}); self.error('GATHERING_CHANGED',self.host,'end')
    def test_rate_limit(self):
        for i in range(10): self.request(str(i))
        self.error('RATE_LIMITED',self.request)
    def test_concurrent_redeem(self):
        r=self.request(); self.host('approve',target_id=r['request_id'])
        with ThreadPoolExecutor(max_workers=2) as p: self.assertEqual(sum('access_token' in x for x in p.map(self.social.redeem,[r,r])),1)
    def test_admin_can_host(self):
        self.assertTrue(self.social.host_action(self.admin,{'gathering_id':self.gid,'action':'party','enabled':True})['gathering']['party_mode'])
    def test_remove_music(self):
        self.host('party',enabled=True); m=self.music(self.owner,'suggest',title='Song')['music'][0]; self.assertEqual(self.host('remove_music',target_id=m['id'])['music'],[])

if __name__=='__main__': unittest.main()
