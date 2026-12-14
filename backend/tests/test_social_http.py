import importlib.util
import tempfile
import unittest
from pathlib import Path
from backend.core_v2.identity import IdentityService
from backend.core_v2.server import create_app

@unittest.skipUnless(importlib.util.find_spec('flask'), 'Flask not installed; run with project venv')
class SocialHTTPTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        service=IdentityService(Path(tmp.name)/'test.sqlite'); service.bootstrap('owner-test-1234','admin-test-1234')
        self.client=create_app(service).test_client()
        login=self.client.post('/api/v2/auth/login',json={'account':'owner','password':'owner-test-1234','device_label':'Test'}).get_json()
        self.headers={'Authorization':'Bearer '+login['access_token']}
    def post(self,path,body,headers=None): return self.client.post('/api/v2/social'+path,json=body,headers=headers)
    def test_guest_lifecycle_http(self):
        self.assertTrue(self.client.get('/api/v2/health').get_json()['social'])
        self.assertEqual(self.post('/start',{'title':'Jantar'}).status_code,401)
        g=self.post('/start',{'title':'Jantar'},self.headers).get_json()['gathering']; gid=g['id']
        r=self.post('/request',{'display_name':'Guest'}).get_json(); self.assertEqual(self.post('/redeem',r).get_json()['state'],'PENDING')
        self.assertEqual(self.post('/host',{'gathering_id':gid,'action':'approve','target_id':r['request_id']},self.headers).status_code,200)
        guest=self.post('/redeem',r).get_json(); h={'Authorization':'Bearer '+guest['access_token']}
        self.assertEqual(self.client.post('/api/v2/control/acquire',headers=h).status_code,401)
        self.assertEqual(self.post('/host',{'gathering_id':gid,'action':'party','enabled':True},h).status_code,401)
        self.assertEqual(self.post('/host',{'gathering_id':gid,'action':'party','enabled':True},self.headers).status_code,200)
        self.assertEqual(self.post('/music',{'gathering_id':gid,'action':'suggest','title':'Song'},h).status_code,200)
        self.assertEqual(self.post('/host',{'gathering_id':gid,'action':'end'},self.headers).status_code,200)
        self.assertEqual(self.client.get('/api/v2/social',headers=h).status_code,401)
    def test_guest_delegation_http(self):
        gid=self.post('/start',{'title':'Jantar'},self.headers).get_json()['gathering']['id']
        r=self.post('/request',{'display_name':'Guest'}).get_json()
        self.post('/host',{'gathering_id':gid,'action':'approve','target_id':r['request_id']},self.headers)
        h={'Authorization':'Bearer '+self.post('/redeem',r).get_json()['access_token']}
        target=self.client.get('/api/v2/social',headers=self.headers).get_json()['guests'][0]['id']
        a={'gathering_id':gid,'action':'audio.volume','args':{'delta':5}}
        self.assertEqual(self.post('/guest/action',a,h).status_code,403)
        grant={'gathering_id':gid,'action':'permission','target_id':target,'permission':'VOLUME','enabled':True}
        self.assertEqual(self.post('/host',grant,self.headers).status_code,200)
        self.assertEqual(self.post('/guest/action',a,h).status_code,200)
        self.assertEqual(self.post('/host',grant|{'enabled':False},self.headers).status_code,200)
        self.assertEqual(self.post('/guest/action',a,h).status_code,403)
    def test_invalid_payload(self):
        self.assertEqual(self.post('/request',{}).status_code,400)
        self.assertEqual(self.post('/redeem',{}).status_code,400)
