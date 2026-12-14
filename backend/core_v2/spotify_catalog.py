"""Optional Spotify Personal catalog integration. No playback or guest access."""
import argparse
import base64
import getpass
import json
import os
import re
import stat
import threading
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .identity import ApiError

CREDENTIALS = Path.home() / '.adega-pilot' / 'spotify.json'
TOKEN_URL = 'https://accounts.spotify.com/api/token'
SEARCH_URL = 'https://api.spotify.com/v1/search'

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def load_credentials(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'r', encoding='utf-8') as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
                raise ValueError('unsafe file permissions')
            data = json.loads(f.read(4097))
        client, secret = data['client_id'], data['client_secret']
        if not all(isinstance(s, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,256}', s) for s in (client, secret)):
            raise ValueError('invalid credentials')
        return client, secret
    except (OSError, ValueError, KeyError, TypeError):
        raise ApiError(503, 'SPOTIFY_NOT_CONFIGURED') from None


def configure(path):
    client = input('Spotify Client ID: ').strip()
    secret = getpass.getpass('Spotify Client Secret (hidden): ').strip()
    if not all(re.fullmatch(r'[A-Za-z0-9_-]{1,256}', s) for s in (client, secret)):
        raise SystemExit('Invalid credentials format.')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Exclusive creation; rotation requires deliberate removal/replacement.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump({'client_id': client, 'client_secret': secret}, f)
    print('Private configuration saved. No credentials printed.')


class SpotifyCatalog:
    def __init__(self, path=CREDENTIALS, opener=None, clock=time.monotonic):
        self.path = Path(path)
        self.opener = opener or build_opener(NoRedirect())
        self.clock = clock
        self.lock = threading.Lock()
        self.token = None
        self.expiry = 0
        self.blocked_until = 0
        self.last_search = -float('inf')

    def _json(self, request):
        try:
            with self.opener.open(request, timeout=3) as response:
                data = response.read(1024 * 1024 + 1)
                if len(data) > 1024 * 1024:
                    raise ValueError('response too large')
                result = json.loads(data)
                if not isinstance(result, dict):
                    raise ValueError('invalid response')
                return result
        except HTTPError as exc:
            try:
                if exc.code == 429:
                    retry = exc.headers.get('Retry-After', '60') if exc.headers else '60'
                    try: seconds = max(1, int(retry))
                    except (ValueError, TypeError): seconds = 60
                    self.blocked_until = self.clock() + seconds
                    raise ApiError(429, 'SPOTIFY_RATE_LIMITED', retry_after=seconds) from None
                if exc.code in (400, 401, 403):
                    self.token = None
                    raise ApiError(503, 'SPOTIFY_ACCESS_DENIED') from None
                raise ApiError(502, 'SPOTIFY_UNAVAILABLE') from None
            finally:
                exc.close()
        except (URLError, OSError, ValueError, TimeoutError):
            raise ApiError(502, 'SPOTIFY_UNAVAILABLE') from None

    def _access_token(self):
        if self.token and self.clock() < self.expiry:
            return self.token
        client, secret = load_credentials(self.path)
        basic = base64.b64encode(f'{client}:{secret}'.encode()).decode()
        data = self._json(Request(TOKEN_URL, data=b'grant_type=client_credentials', headers={
            'Authorization': 'Basic ' + basic, 'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json'}, method='POST'))
        token, expires = data.get('access_token'), data.get('expires_in')
        if not isinstance(token, str) or not token or not isinstance(expires, int) or expires <= 0:
            raise ApiError(502, 'SPOTIFY_UNAVAILABLE')
        self.token, self.expiry = token, self.clock() + max(0, expires - 30)
        return token

    def search(self, query):
        if not isinstance(query, str) or not 2 <= len(query.strip()) <= 100 or any(ord(c)<32 for c in query):
            raise ApiError(400, 'INVALID_SPOTIFY_QUERY')
        with self.lock:
            now = self.clock()
            if now < self.blocked_until:
                raise ApiError(429, 'SPOTIFY_RATE_LIMITED', retry_after=max(1,int(self.blocked_until-now)))
            if now - self.last_search < 1:
                raise ApiError(429, 'SPOTIFY_RATE_LIMITED', retry_after=1)
            self.last_search = now
            token = self._access_token()
            params = urlencode({'q': query.strip(), 'type':'track', 'market':'PT', 'limit':10})
            data = self._json(Request(SEARCH_URL + '?' + params, headers={'Authorization':'Bearer '+token,'Accept':'application/json'}))
            tracks = data.get('tracks')
            if not isinstance(tracks, dict) or not isinstance(tracks.get('items'), list):
                raise ApiError(502, 'SPOTIFY_UNAVAILABLE')
            out = []
            for track in tracks['items'][:10]:
                if not isinstance(track, dict): continue
                track_id, title = track.get('id'), track.get('name')
                if not isinstance(track_id, str) or not re.fullmatch(r'[A-Za-z0-9]{22}', track_id) or not isinstance(title, str): continue
                artists = track.get('artists')
                if not isinstance(artists, list): continue
                names = [a['name'] for a in artists if isinstance(a,dict) and isinstance(a.get('name'),str)]
                if not names: continue
                out.append({'id':track_id,'title':title,'artist':', '.join(names),
                            'url':'https://open.spotify.com/track/'+track_id})
            return out


def owner_search(service, catalog, token, body):
    # Verify a current permanent OWNER session before any network call.
    if service.me(token)['role'] != 'OWNER':
        raise ApiError(403, 'FORBIDDEN')
    if not isinstance(body, dict) or set(body) != {'query'}:
        raise ApiError(400, 'INVALID_SPOTIFY_QUERY')
    result = catalog.search(body['query'])
    # Recheck after network call, in case the session was replaced/revoked.
    if service.me(token)['role'] != 'OWNER':
        raise ApiError(403, 'FORBIDDEN')
    return {'source':'Spotify', 'tracks': result}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('configure')
    search=sub.add_parser('search'); search.add_argument('query')
    args=parser.parse_args()
    if args.command=='configure':
        try: configure(CREDENTIALS)
        except FileExistsError: parser.error('Configuration already exists; preserve or deliberately replace it.')
    else:
        try:
            results=SpotifyCatalog().search(args.query)
            print('Spotify — catálogo (PT)')
            for t in results: print(f"{t['title']} — {t['artist']} | {t['url']}")
            if not results: print('Sem resultados.')
        except ApiError as exc:
            parser.exit(1, f'{exc.code}\n')

if __name__=='__main__': main()
