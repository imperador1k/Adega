import unittest
from backend.tests import test_social
from backend.core_v2.social import SocialService, GUEST_TTL
from backend.core_v2.control import ControlManager

class RecordingAdapter:
    def __init__(self): self.calls=[]
    def dispatch(self, action, args): self.calls.append((action,args)); return 'dispatched'

class DelegationTests(unittest.TestCase):
    login=test_social.SocialTests.login
    error=test_social.SocialTests.error
    host=test_social.SocialTests.host
    request=test_social.SocialTests.request
    guest=test_social.SocialTests.guest
    music=test_social.SocialTests.music
    def setUp(self):
        test_social.SocialTests.setUp(self)
        self.adapter=RecordingAdapter(); self.t=0
        self.social=SocialService(self.identity,self.adapter,monotonic=lambda:self.t)
        self.token=self.guest(); self.target=self.social.snapshot(self.owner)['guests'][0]['id']
    def grant(self,p,enabled=True,target=None): return self.host('permission',target_id=target or self.target,permission=p,enabled=enabled)
    def action(self,name='audio.volume',args=None,token=None):
        return self.social.guest_action(token or self.token,{'gathering_id':self.gid,'action':name,'args':{'delta':5} if args is None else args})
    def test_denied_by_default(self):
        self.error('FORBIDDEN',self.action); self.assertEqual(self.adapter.calls,[])
    def test_grant_dispatch_revoke(self):
        self.grant('VOLUME'); self.assertIn('VOLUME',self.social.snapshot(self.token)['permissions']); self.action(); self.assertEqual(self.adapter.calls,[('audio.volume',{'delta':5})]); self.grant('VOLUME',False); self.t+=1; self.error('FORBIDDEN',self.action)
    def test_independent_permissions(self):
        self.grant('PLAYBACK'); self.action('media.transport',{'operation':'next'}); self.t+=1; self.error('FORBIDDEN',self.action)
    def test_safe_app_allowlist(self):
        self.grant('LAUNCH_SAFE_APP'); self.action('app.launch',{'id':'spotify'}); self.t+=1; self.error('FORBIDDEN',self.action,'app.launch',{'id':'steam'})
    def test_no_pointer_keyboard_home(self):
        for p in ('VOLUME','PLAYBACK','LAUNCH_SAFE_APP'): self.grant(p)
        for name,args in [('pointer.move',{'dx':1,'dy':1}),('keyboard.text',{'text':'test'}),('app.home',{})]: self.error('FORBIDDEN',self.action,name,args)
    def test_guest_cannot_grant(self):
        self.error('UNAUTHENTICATED',self.social.host_action,self.token,{'gathering_id':self.gid,'action':'permission','target_id':self.target,'permission':'VOLUME','enabled':True})
    def test_owner_lease_priority(self):
        self.grant('VOLUME'); control=ControlManager(self.identity); gen=control.acquire(self.owner)['controller']['generation']; self.assertFalse(self.social.snapshot(self.token)['remote_available']); self.error('CONTROL_BUSY',self.action); control.release(self.owner,{'generation':gen}); self.action()
    def test_admin_lease_priority(self):
        self.grant('VOLUME'); ControlManager(self.identity).acquire(self.admin); self.error('CONTROL_BUSY',self.action)
    def test_revoked_guest(self):
        self.grant('VOLUME'); self.host('revoke',target_id=self.target); self.error('UNAUTHENTICATED',self.action)
    def test_end_gathering(self):
        self.grant('VOLUME'); self.host('end'); self.error('UNAUTHENTICATED',self.action)
    def test_expired_guest(self):
        self.grant('VOLUME'); self.now+=GUEST_TTL; self.error('UNAUTHENTICATED',self.action)
    def test_rate_limit(self):
        self.grant('VOLUME'); self.action(); self.error('RATE_LIMITED',self.action); self.t+=0.5; self.action(); self.assertEqual(len(self.adapter.calls),2)
    def test_bad_args(self):
        self.grant('VOLUME'); self.error('INVALID_ACTION_ARGS',self.action,'audio.volume',{'delta':100}); self.assertFalse(self.adapter.calls)
    def test_invalid_permission_and_target(self):
        self.error('INVALID_REQUEST',self.grant,'POINTER'); self.error('GUEST_CHANGED',self.grant,'VOLUME',True,'missing')
    def test_per_guest_isolation(self):
        other=self.guest('Other'); self.grant('VOLUME'); self.error('FORBIDDEN',self.action,token=other); self.action()
    def test_music_permission_toggle(self):
        self.host('party',enabled=True); self.grant('SUGGEST_MUSIC',False); self.error('FORBIDDEN',self.music,self.token,'suggest',title='Song'); self.grant('SUGGEST_MUSIC'); self.music(self.token,'suggest',title='Song')
    def test_no_permanent_access(self):
        self.grant('VOLUME'); self.error('UNAUTHENTICATED',ControlManager(self.identity).acquire,self.token); self.error('FORBIDDEN',self.action,token=self.owner)
    def test_stale_gathering(self):
        self.grant('VOLUME'); self.error('GATHERING_CHANGED',self.social.guest_action,self.token,{'gathering_id':'old','action':'audio.volume','args':{'delta':5}})

if __name__=='__main__': unittest.main()
