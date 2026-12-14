import io, json, tempfile, unittest
from pathlib import Path
from urllib.error import HTTPError
from backend.core_v2.identity import IdentityService, ApiError
from backend.core_v2.social import SocialService
from backend.core_v2.music_catalog import MusicCatalog, authorized_search, search_query, ENDPOINT

ROW={'id':'12345678-1234-1234-1234-123456789abc','title':'Get Lucky','artist-credit':[{'name':'Daft Punk','joinphrase':' feat. '},{'artist':{'name':'Pharrell Williams'}}]}
class Reply(io.BytesIO):
    def geturl(self): return ENDPOINT
class Tests(unittest.TestCase):
    def setUp(self):
        self.calls=[]; self.now=100
        def open_(request,timeout):
            self.calls.append(request)
            return Reply(json.dumps({'recordings':[ROW,ROW]}).encode())
        self.catalog=MusicCatalog(open_,lambda:self.now)
    def error(self, code, fn, *args):
        with self.assertRaises(ApiError) as caught: fn(*args)
        self.assertEqual(caught.exception.code,code)
    def test_results(self):
        result=self.catalog.search('Daft Punk')
        self.assertEqual(len(result),1); self.assertEqual(result[0]['artist'],'Daft Punk feat. Pharrell Williams'); self.assertEqual(result[0]['title'],'Get Lucky')
    def test_query(self):
        self.assertIn('artist:"Daft"',search_query('Daft Punk')); self.assertIn('\\"',search_query('ab"cd'))
    def test_bad_query(self):
        for q in ['', 'a', 'x'*121, 'a\nb', None]: self.error('INVALID_SOCIAL_TEXT', self.catalog.search,q)
        self.assertEqual(self.calls,[])
    def test_cache(self):
        self.catalog.search('Daft Punk'); self.catalog.search('Daft Punk'); self.assertEqual(len(self.calls),1)
    def test_rate(self):
        self.catalog.search('Daft Punk'); self.error('RATE_LIMITED',self.catalog.search,'Queen'); self.now+=2; self.catalog.search('Queen'); self.assertEqual(len(self.calls),2)
    def test_backoff(self):
        def fail(*a,**k): raise HTTPError(ENDPOINT,503,'busy',{'Retry-After':'60'},None)
        self.catalog.opener=fail; self.error('RATE_LIMITED',self.catalog.search,'Queen'); self.now+=30; self.error('RATE_LIMITED',self.catalog.search,'Beatles')
    def test_bad_response(self):
        self.catalog.opener=lambda *a,**k: Reply(b'not json'); self.error('CATALOG_UNAVAILABLE',self.catalog.search,'Queen')
    def test_authorization(self):
        with tempfile.TemporaryDirectory() as tmp:
            identity=IdentityService(Path(tmp)/'db'); identity.bootstrap('owner-test-1234','admin-test-1234')
            owner=identity.login({'account':'owner','password':'owner-test-1234','device_label':'test'})['access_token']; social=SocialService(identity)
            gid=social.start(owner,{'title':'test'})['gathering']['id']; data={'gathering_id':gid,'query':'Queen'}
            self.error('UNAUTHENTICATED',authorized_search,social,self.catalog,None,data)
            self.error('PARTY_DISABLED',authorized_search,social,self.catalog,owner,data)
            def host(action,**kw): return social.host_action(owner,{'gathering_id':gid,'action':action,**kw})
            host('party',enabled=True); req=social.request_access({'display_name':'Guest'}); host('approve',target_id=req['request_id']); guest=social.redeem(req)['access_token']
            target=social.snapshot(owner)['guests'][0]['id']; host('permission',target_id=target,permission='SUGGEST_MUSIC',enabled=False)
            self.error('FORBIDDEN',authorized_search,social,self.catalog,guest,data); self.assertEqual(self.calls,[])
            host('permission',target_id=target,permission='SUGGEST_MUSIC',enabled=True); self.assertEqual(authorized_search(social,self.catalog,guest,data)['provider'],'MusicBrainz')
            self.assertEqual(authorized_search(social,self.catalog,owner,data)['results'][0]['title'],'Get Lucky')
            host('end'); self.error('UNAUTHENTICATED',authorized_search,social,self.catalog,guest,data)
    def test_revocation_during_lookup(self):
        with tempfile.TemporaryDirectory() as tmp:
            identity=IdentityService(Path(tmp)/'db'); identity.bootstrap('owner-test-1234','admin-test-1234')
            owner=identity.login({'account':'owner','password':'owner-test-1234','device_label':'test'})['access_token']; social=SocialService(identity)
            gid=social.start(owner,{'title':'test'})['gathering']['id']; data={'gathering_id':gid,'query':'Queen'}
            social.host_action(owner,{'gathering_id':gid,'action':'party','enabled':True})
            def end(*a,**kw):
                social.host_action(owner,{'gathering_id':gid,'action':'end'}); return []
            self.catalog.search=end; self.error('GATHERING_CHANGED',authorized_search,social,self.catalog,owner,data)
if __name__=='__main__': unittest.main()
