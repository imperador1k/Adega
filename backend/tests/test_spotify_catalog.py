import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlparse, parse_qs
from backend.core_v2.spotify_catalog import SpotifyCatalog, owner_search, load_credentials, NoRedirect
from backend.core_v2.identity import ApiError

TRACK={'id':'A'*22,'name':'Song','artists':[{'name':'Artist'}]}
class Opener:
    def __init__(self,*responses): self.responses=list(responses); self.requests=[]
    def open(self,req,timeout):
        self.requests.append(req)
        r=self.responses.pop(0)
        if isinstance(r,Exception): raise r
        return io.BytesIO(json.dumps(r).encode())
class Identity:
    def __init__(self,*roles): self.roles=list(roles)
    def me(self,token):
        if not token: raise ApiError(401,'UNAUTHENTICATED')
        return {'role':self.roles.pop(0)}
class SpotifyTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'spotify.json'; self.path.write_text('{"client_id":"abc","client_secret":"def"}'); self.path.chmod(0o600)
        self.now=100
    def catalog(self,*results):
        self.opener=Opener(*results)
        return SpotifyCatalog(self.path,self.opener,lambda:self.now)
    def token(self): return {'access_token':'example','expires_in':3600}
    def tracks(self): return {'tracks':{'items':[TRACK]}}
    def error(self,code,func):
        with self.assertRaises(ApiError) as err: func()
        self.assertEqual(err.exception.code,code)
    def test_search_and_market(self):
        c=self.catalog(self.token(),self.tracks())
        result=c.search('A & B'); self.assertEqual(result,[{'id':'A'*22,'title':'Song','artist':'Artist','url':'https://open.spotify.com/track/'+'A'*22}])
        self.assertEqual(parse_qs(urlparse(self.opener.requests[1].full_url).query),{'q':['A & B'],'type':['track'],'market':['PT'],'limit':['10']})
        self.assertEqual(self.opener.requests[0].get_header('Authorization'),'Basic YWJjOmRlZg==')
        self.assertEqual(self.opener.requests[1].get_header('Authorization'),'Bearer example')
    def test_token_reuse(self):
        c=self.catalog(self.token(),self.tracks(),self.tracks()); c.search('one'); self.now+=2; c.search('two'); self.assertEqual(len(self.opener.requests),3)
    def test_expiry(self):
        c=self.catalog(self.token(),self.tracks(),self.token(),self.tracks()); c.search('one'); self.now+=3601; c.search('two'); self.assertEqual(len(self.opener.requests),4)
    def test_local_throttle(self):
        c=self.catalog(self.token(),self.tracks()); c.search('one'); self.error('SPOTIFY_RATE_LIMITED',lambda:c.search('two')); self.assertEqual(len(self.opener.requests),2)
    def test_remote_throttle(self):
        c=self.catalog(self.token(),HTTPError('https://api.spotify.com',429,'x',{'Retry-After':'60'},io.BytesIO(b'')),self.tracks()); self.error('SPOTIFY_RATE_LIMITED',lambda:c.search('one')); self.now+=30; self.error('SPOTIFY_RATE_LIMITED',lambda:c.search('two')); self.now+=31; self.assertEqual(len(c.search('two')),1)
    def test_missing_secret(self):
        self.path.unlink(); c=self.catalog(); self.error('SPOTIFY_NOT_CONFIGURED',lambda:c.search('one')); self.assertFalse(self.opener.requests)
    def test_unsafe_permissions(self):
        self.path.chmod(0o644); self.error('SPOTIFY_NOT_CONFIGURED',lambda:load_credentials(self.path))
    def test_symlink(self):
        p=self.path.with_name('symlink'); p.symlink_to(self.path); self.error('SPOTIFY_NOT_CONFIGURED',lambda:load_credentials(p))
    def test_invalid_queries(self):
        c=self.catalog();
        for q in (None,'a','x'*101,'foo\nbar'):
            self.error('INVALID_SPOTIFY_QUERY',lambda:c.search(q))
        self.assertFalse(self.opener.requests)
    def test_invalid_response(self):
        c=self.catalog(self.token(),{'wrong':True}); self.error('SPOTIFY_UNAVAILABLE',lambda:c.search('one'))
    def test_bad_credentials(self):
        c=self.catalog(HTTPError('https://accounts.spotify.com',401,'x',{},io.BytesIO(b''))); self.error('SPOTIFY_ACCESS_DENIED',lambda:c.search('one'))
    def test_owner_only(self):
        c=self.catalog();
        for role in ('ADMIN','GUEST'):
            self.error('FORBIDDEN',lambda:owner_search(Identity(role),c,'token',{'query':'one'}))
        self.error('UNAUTHENTICATED',lambda:owner_search(Identity(),c,None,{'query':'one'})); self.assertFalse(self.opener.requests)
    def test_owner_success(self):
        c=self.catalog(self.token(),self.tracks()); self.assertEqual(owner_search(Identity('OWNER','OWNER'),c,'token',{'query':'one'})['source'],'Spotify')
    def test_owner_rechecked(self):
        c=self.catalog(self.token(),self.tracks()); self.error('FORBIDDEN',lambda:owner_search(Identity('OWNER','ADMIN'),c,'token',{'query':'one'}))
    def test_invalid_body(self):
        c=self.catalog(); self.error('INVALID_SPOTIFY_QUERY',lambda:owner_search(Identity('OWNER'),c,'token',{'query':'one','extra':1})); self.assertFalse(self.opener.requests)
    def test_redirect_denied(self): self.assertIsNone(NoRedirect().redirect_request(None,None,302,'',{},'https://example.com'))
    def test_bad_tracks_ignored(self):
        c=self.catalog(self.token(),{'tracks':{'items':[None,{'id':'bad','name':'x'},TRACK]}}); self.assertEqual(len(c.search('one')),1)
if __name__=='__main__': unittest.main()
