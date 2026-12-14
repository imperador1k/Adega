"""No real OS input is executed by these tests."""
import tempfile
import unittest
from pathlib import Path
from backend.core_v2.identity import IdentityService, ApiError
from backend.core_v2.control import ControlManager
from backend.core_v2.remote import RemoteEngine, validate_action

class Spy:
    def __init__(self): self.calls=[]
    def dispatch(self, action,args): self.calls.append((action,args))

class RemoteValidationTests(unittest.TestCase):
    def test_valid_actions(self):
        cases={'pointer.move':{'dx':-200,'dy':200},'pointer.click':{'button':'left','count':2},'pointer.scroll':{'steps':-1},'keyboard.key':{'key':'Return'},'keyboard.text':{'text':'Canção'},'app.launch':{'id':'spotify'},'app.home':{},'audio.volume':{'delta':5},'audio.mute':{},'media.transport':{'operation':'next'}}
        for action,args in cases.items():
            with self.subTest(action=action): self.assertEqual(validate_action({'generation':1,'action':action,'args':args}),(1,action,args))
    def test_bad_arguments(self):
        cases=[('pointer.move',{'dx':True,'dy':1}),('pointer.move',{'dx':201,'dy':0}),('pointer.click',{'button':'middle','count':1}),('pointer.scroll',{'steps':0}),('keyboard.key',{'key':'Ctrl+Alt+Delete'}),('keyboard.text',{'text':'a\n'}),('keyboard.text',{'text':'a'*257}),('app.launch',{'id':['spotify']}),('app.launch',{'id':'sh'}),('audio.volume',{'delta':11}),('audio.mute',{'extra':1}),('media.transport',{'operation':'unknown'})]
        for action,args in cases:
            with self.subTest(action=action,args=args):
                with self.assertRaises(ApiError) as err: validate_action({'generation':1,'action':action,'args':args})
                self.assertEqual(err.exception.code,'INVALID_ACTION_ARGS')
    def test_unknown_action_and_no_power(self):
        for action in ('system.shutdown','shell','pointer.down','pointer.up'):
            with self.assertRaises(ApiError) as err: validate_action({'generation':1,'action':action,'args':{}})
            self.assertEqual(err.exception.code,'UNKNOWN_ACTION')
    def test_invalid_envelope(self):
        for data in (None,[],{}, {'generation':True,'action':'app.home','args':{}}, {'generation':1,'action':'app.home','args':{},'extra':1}):
            with self.assertRaises(ApiError): validate_action(data)

class RemoteAuthorizationTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.now=1000
        self.identity=IdentityService(Path(temp.name)/'test.sqlite',clock=lambda:self.now)
        self.identity.bootstrap('owner-test-1234','admin-test-1234')
        self.control=ControlManager(self.identity); self.spy=Spy(); self.engine=RemoteEngine(self.control,self.spy)
        self.o=self.login('owner'); self.a=self.login('admin')
    def login(self, account, **extra):
        return self.identity.login({'account':account,'password':account+'-test-1234','device_label':'Test',**extra})
    def token(self, role='o'): return getattr(self,role)['access_token']
    def acquire(self, role='o'): return self.control.acquire(self.token(role))['controller']['generation']
    def execute(self, role, gen, action='pointer.move',args=None):
        return self.engine.execute(self.token(role),{'generation':gen,'action':action,'args':{'dx':10,'dy':-5} if args is None else args})
    def denied(self, role, gen, code):
        with self.assertRaises(ApiError) as err: self.execute(role,gen)
        self.assertEqual(err.exception.code,code); self.assertEqual(self.spy.calls,[])
    def test_owner_preview(self):
        g=self.acquire(); response=self.execute('o',g)
        self.assertEqual(response,{'status':'accepted','mode':'simulation','action':'pointer.move','generation':g,'executed':False})
        self.assertEqual(self.spy.calls,[('pointer.move',{'dx':10,'dy':-5})])
    def test_admin_preview(self):
        g=self.acquire('a'); self.assertFalse(self.execute('a',g)['executed'])
    def test_no_lease(self): self.denied('o',1,'STALE_CONTROL')
    def test_non_holder(self): self.denied('a',self.acquire(),'STALE_CONTROL')
    def test_preempted(self):
        g=self.acquire('a'); self.acquire(); self.denied('a',g,'STALE_CONTROL')
    def test_old_generation_same_user(self):
        g=self.acquire(); self.control.release(self.token(),{'generation':g}); self.acquire(); self.denied('o',g,'STALE_CONTROL')
    def test_timeout(self):
        g=self.acquire(); self.now+=30; self.denied('o',g,'STALE_CONTROL')
    def test_logout(self):
        g=self.acquire(); self.identity.logout(self.token()); self.denied('o',g,'UNAUTHENTICATED')
    def test_device_switch(self):
        g=self.acquire(); self.login('owner',replace_session_id=self.o['session_id']); self.denied('o',g,'UNAUTHENTICATED')
    def test_text_not_in_response_or_audit(self):
        g=self.acquire(); secret='Private test text'; response=self.execute('o',g,'keyboard.text',{'text':secret})
        self.assertNotIn(secret,str(response)); self.assertNotIn(secret,str(self.identity.audit_history(self.token())))
    def test_no_token(self):
        with self.assertRaises(ApiError) as err: self.engine.execute(None,{'generation':1,'action':'app.home','args':{}})
        self.assertEqual(err.exception.code,'UNAUTHENTICATED'); self.assertEqual(self.spy.calls,[])
    def test_default_adapter_does_not_execute(self):
        g=self.acquire(); result=RemoteEngine(self.control).execute(self.token(),{'generation':g,'action':'app.launch','args':{'id':'spotify'}})
        self.assertFalse(result['executed'])
