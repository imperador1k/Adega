"""Public music metadata (MusicBrainz); no Spotify account or credentials."""
import argparse
import json
import re
import threading
import time
from collections import OrderedDict
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .identity import ApiError
from .social import clean, obj

ENDPOINT = 'https://musicbrainz.org/ws/2/recording'
USER_AGENT = 'ADEGA-PrivateEntertainment/0.10.2'


def search_query(value):
    value = clean(value, 120)
    if len(value) < 2: raise ApiError(400, 'INVALID_SOCIAL_TEXT')
    # Each word must match the title or artist; quote to disable Lucene operators.
    words = value.split()
    if len(words) > 12: raise ApiError(400, 'INVALID_SOCIAL_TEXT')
    def quote(word): return '"' + word.replace('\\', '\\\\').replace('"', '\\"') + '"'
    return ' AND '.join(f'(recording:{quote(w)} OR artist:{quote(w)})' for w in words)


def text_field(value):
    if not isinstance(value, str): return ''
    return ' '.join(value.split())[:100]


def parse_results(data):
    if not isinstance(data, dict) or not isinstance(data.get('recordings'), list):
        raise ApiError(502, 'CATALOG_UNAVAILABLE')
    results = []; seen = set()
    for r in data['recordings']:
        if not isinstance(r, dict): continue
        mbid = r.get('id'); title = text_field(r.get('title'))
        if not title or not isinstance(mbid,str) or not re.fullmatch(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', mbid): continue
        credits = r.get('artist-credit', [])
        if not isinstance(credits, list): continue
        artist = ''
        for c in credits:
            if not isinstance(c, dict): continue
            a = c.get('artist'); name = c.get('name') or (a.get('name') if isinstance(a,dict) else '')
            artist += (name if isinstance(name,str) else '') + (c.get('joinphrase') if isinstance(c.get('joinphrase'),str) else '')
        artist = text_field(artist)
        key = (title.casefold(),artist.casefold())
        if key in seen: continue
        seen.add(key)
        results.append({'id':mbid,'title':title,'artist':artist})
        if len(results) >= 10: break
    return results


class MusicCatalog:
    def __init__(self, opener=urlopen, clock=time.monotonic):
        self.opener=opener; self.clock=clock; self.lock=threading.Lock()
        self.next_request=0; self.cache=OrderedDict()

    def search(self, value):
        query = search_query(value)
        # Do not block concurrent Flask requests while the external service is slow.
        if not self.lock.acquire(blocking=False): raise ApiError(429,'RATE_LIMITED')
        try:
            now=self.clock(); cached=self.cache.get(query)
            if cached and cached[0] > now:
                self.cache.move_to_end(query); return cached[1]
            if now < self.next_request: raise ApiError(429,'RATE_LIMITED')
            self.next_request=now+1.1
            request=Request(ENDPOINT+'?'+urlencode({'query':query,'fmt':'json','limit':25}), headers={'User-Agent':USER_AGENT,'Accept':'application/json'})
            try:
                with self.opener(request,timeout=3) as response:
                    if response.geturl().split('?')[0] != ENDPOINT:
                        raise ApiError(502,'CATALOG_UNAVAILABLE')
                    raw=response.read(2_000_001)
                    if len(raw)>2_000_000: raise ApiError(502,'CATALOG_UNAVAILABLE')
                    result=parse_results(json.loads(raw))
            except HTTPError as e:
                if e.code in (429,503):
                    delay=e.headers.get('Retry-After','') if e.headers else ''
                    self.next_request=self.clock()+max(30,min(3600,int(delay))) if delay.isdigit() else self.clock()+30
                    raise ApiError(429,'RATE_LIMITED') from None
                raise ApiError(502,'CATALOG_UNAVAILABLE') from None
            except (URLError, OSError, ValueError): raise ApiError(502,'CATALOG_UNAVAILABLE') from None
            self.cache[query]=(self.clock()+600,result)
            self.cache.move_to_end(query)
            while len(self.cache)>128: self.cache.popitem(last=False)
            return result
        finally: self.lock.release()


def authorized_search(social, catalog, token, data):
    data=obj(data)
    if set(data) != {'gathering_id','query'}: raise ApiError(400,'INVALID_REQUEST')
    def authorize():
        with social.identity.transaction() as db:
            actor=social._actor(db,token)
            g=social._require_open(db,data)
            if not g['party_mode_enabled']: raise ApiError(409,'PARTY_DISABLED')
            if actor['role']=='GUEST' and 'SUGGEST_MUSIC' not in social._permissions(db,actor['guest_access_id']):
                raise ApiError(403,'FORBIDDEN')
    authorize()
    # No SQLite write transaction is held during the external HTTP request.
    result=catalog.search(data['query'])
    authorize()
    return {'provider':'MusicBrainz','results':result}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('command',choices=['search']); p.add_argument('query'); args=p.parse_args()
    try: print(json.dumps(MusicCatalog().search(args.query),ensure_ascii=False,indent=2))
    except ApiError as e: p.exit(1,e.code+'\n')

if __name__=='__main__': main()
