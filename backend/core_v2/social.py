"""Local gatherings. Guest credentials are deliberately separate from remote input auth."""
import secrets
import time
from .control import ControlManager, GUEST_REMOTE
from .remote import PreviewAdapter, validate_action
from .identity import ApiError, verifier

REQUEST_TTL = 600
GUEST_TTL = 24 * 3600
DELEGATABLE = frozenset({'VOLUME','PLAYBACK','LAUNCH_SAFE_APP','SUGGEST_MUSIC','VOTE_MUSIC'})
SAFE_APPS = frozenset({'spotify','youtube','kodi'})
GUEST_ACTIONS = {'audio.volume':'VOLUME','audio.mute':'VOLUME',
                 'media.transport':'PLAYBACK','app.launch':'LAUNCH_SAFE_APP'}


def clean(value, limit, required=True):
    if not isinstance(value, str) or len(value) > limit or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ApiError(400, 'INVALID_SOCIAL_TEXT')
    value = value.strip()
    if required and not value:
        raise ApiError(400, 'INVALID_SOCIAL_TEXT')
    return value


def obj(data):
    if not isinstance(data, dict):
        raise ApiError(400, 'INVALID_REQUEST')
    return data


class SocialService:
    def __init__(self, identity, adapter=None, monotonic=time.monotonic):
        self.identity = identity
        self.control = ControlManager(identity)
        self.adapter = PreviewAdapter() if adapter is None else adapter
        self.monotonic = monotonic
        self.last_guest_action = None

    def _permissions(self, db, guest_id):
        permissions = [r[0] for r in db.execute('SELECT permission FROM guest_permissions WHERE guest_access_id=? ORDER BY permission',(guest_id,))]
        if getattr(self.identity, 'guest_remote_enabled', False) and db.execute('SELECT 1 FROM guest_remote_grants WHERE guest_access_id=?', (guest_id,)).fetchone():
            permissions.append(GUEST_REMOTE)
        return permissions

    def _now(self):
        return int(self.identity.clock())

    def _open(self, db):
        return db.execute('SELECT * FROM gatherings WHERE ended_at IS NULL').fetchone()

    def _require_open(self, db, data):
        g = self._open(db)
        if not g or g['id'] != obj(data).get('gathering_id'):
            raise ApiError(409, 'GATHERING_CHANGED')
        return g

    def _expire(self, db):
        db.execute("UPDATE access_requests SET state='EXPIRED' WHERE state IN ('PENDING','APPROVED') AND expires_at<=?", (self._now(),))

    def _actor(self, db, token):
        try:
            return self.identity.authenticated(db, token)
        except ApiError as e:
            if e.code != 'UNAUTHENTICATED': raise
        if not isinstance(token, str) or not 1 <= len(token) <= 128:
            raise ApiError(401, 'UNAUTHENTICATED')
        row = db.execute('''SELECT s.*, 'GUEST' AS role, ga.display_name, ga.gathering_id
          FROM sessions s JOIN guest_access ga ON ga.id=s.guest_access_id
          JOIN gatherings g ON g.id=ga.gathering_id WHERE s.token_verifier=? AND s.status='ACTIVE'
          AND s.expires_at>? AND ga.revoked_at IS NULL AND (ga.expires_at IS NULL OR ga.expires_at>?) AND g.ended_at IS NULL''',
          (verifier(token),self._now(),self._now())).fetchone()
        if not row: raise ApiError(401,'UNAUTHENTICATED')
        return row

    def _snapshot(self, db, actor):
        g = self._open(db)
        if not g: return {'gathering':None,'requests':[],'guests':[],'music':[]}
        host = actor['role'] != 'GUEST'
        if not host and not db.execute("SELECT 1 FROM guest_permissions WHERE guest_access_id=? AND permission='VIEW_QUEUE'",(actor['guest_access_id'],)).fetchone():
            raise ApiError(403,'FORBIDDEN')
        self._expire(db)
        requests = [dict(r) for r in db.execute("SELECT id,display_name,state FROM access_requests WHERE gathering_id=? AND state IN ('PENDING','APPROVED') ORDER BY requested_at",(g['id'],))] if host else []
        guests = [dict(r) for r in db.execute('''SELECT ga.id,ga.display_name FROM guest_access ga JOIN sessions s ON s.guest_access_id=ga.id
            WHERE ga.gathering_id=? AND ga.revoked_at IS NULL AND s.status='ACTIVE' AND s.expires_at>? AND (ga.expires_at IS NULL OR ga.expires_at>?) ORDER BY ga.approved_at''',(g['id'],self._now(),self._now()))] if host else []
        for guest in guests:
            guest['permissions'] = self._permissions(db,guest['id'])
        music = [dict(r) for r in db.execute('''SELECT m.id,m.title,m.artist,m.status,COUNT(v.id) AS votes,
          MAX(CASE WHEN v.account_id=? OR v.guest_access_id=? THEN 1 ELSE 0 END) AS voted
          FROM music_requests m LEFT JOIN votes v ON v.request_id=m.id WHERE m.gathering_id=? AND m.status='PENDING'
          GROUP BY m.id ORDER BY votes DESC,m.created_at,m.id''',(actor['account_id'],actor['guest_access_id'],g['id']))]
        return {'gathering':{'id':g['id'],'title':g['title'],'party_mode':bool(g['party_mode_enabled'])},'requests':requests,'guests':guests,'music':music,
                'permissions': [] if host else self._permissions(db,actor['guest_access_id']),
                'guest_remote_supported': getattr(self.identity,'guest_remote_enabled',False),
                'remote_available': self.control._current(db,self._now()) is None}

    def snapshot(self, token):
        with self.identity.transaction() as db:
            return self._snapshot(db,self._actor(db,token))

    def start(self, token, data):
        title=clean(obj(data).get('title'),80)
        with self.identity.transaction() as db:
            actor=self.identity.authenticated(db,token)
            if self._open(db): raise ApiError(409,'GATHERING_ACTIVE')
            gid=secrets.token_hex(16)
            db.execute('INSERT INTO gatherings(id,title,created_by,started_at) VALUES (?,?,?,?)',(gid,title,actor['account_id'],self._now()))
            self.identity.audit(db,actor['account_id'],'GATHERING_START',gid)
            return self._snapshot(db,actor)

    def host_action(self, token, data):
        data=obj(data)
        with self.identity.transaction() as db:
            actor=self.identity.authenticated(db,token)
            g=self._require_open(db,data); gid=g['id']; now=self._now(); action=data.get('action'); target=data.get('target_id')
            if action=='party':
                enabled=data.get('enabled')
                if type(enabled) is not bool: raise ApiError(400,'INVALID_REQUEST')
                db.execute('UPDATE gatherings SET party_mode_enabled=? WHERE id=?',(int(enabled),gid))
                self.identity.audit(db,actor['account_id'],'PARTY_ON' if enabled else 'PARTY_OFF',gid)
            elif action=='end':
                db.execute('UPDATE gatherings SET ended_at=?,party_mode_enabled=0 WHERE id=?',(now,gid))
                db.execute("UPDATE access_requests SET state='INVALIDATED' WHERE gathering_id=? AND state IN ('PENDING','APPROVED')",(gid,))
                for row in db.execute("SELECT s.id FROM sessions s JOIN guest_access ga ON ga.id=s.guest_access_id WHERE ga.gathering_id=? AND s.status='ACTIVE'",(gid,)).fetchall():
                    self.identity.end_session(db,row['id'],'REVOKED','GATHERING_END',now)
                db.execute('UPDATE guest_access SET revoked_at=? WHERE gathering_id=? AND revoked_at IS NULL',(now,gid))
                self.identity.audit(db,actor['account_id'],'GATHERING_END',gid)
            elif action in ('approve','reject'):
                self._expire(db)
                if not isinstance(target,str): raise ApiError(400,'INVALID_REQUEST')
                changed=db.execute("UPDATE access_requests SET state=?,reviewed_by=? WHERE id=? AND gathering_id=? AND state='PENDING' AND expires_at>?",
                    ('APPROVED' if action=='approve' else 'REJECTED',actor['account_id'],target,gid,now)).rowcount
                if not changed: raise ApiError(409,'REQUEST_CHANGED')
                self.identity.audit(db,actor['account_id'],'GUEST_APPROVE' if action=='approve' else 'GUEST_REJECT',target)
            elif action=='permission':
                permission=data.get('permission'); enabled=data.get('enabled')
                if not isinstance(target,str) or not isinstance(permission,str) or (permission not in DELEGATABLE and not (permission == GUEST_REMOTE and getattr(self.identity,'guest_remote_enabled',False))) or type(enabled) is not bool:
                    raise ApiError(400,'INVALID_REQUEST')
                if not db.execute("""SELECT 1 FROM guest_access ga JOIN sessions s ON s.guest_access_id=ga.id
                        WHERE ga.id=? AND ga.gathering_id=? AND ga.revoked_at IS NULL
                        AND (ga.expires_at IS NULL OR ga.expires_at>?) AND s.status='ACTIVE' AND s.expires_at>?""",(target,gid,now,now)).fetchone():
                    raise ApiError(409,'GUEST_CHANGED')
                if permission == GUEST_REMOTE:
                    if enabled:
                        changed=db.execute('INSERT OR IGNORE INTO guest_remote_grants VALUES (?)',(target,)).rowcount
                    else:
                        changed=db.execute('DELETE FROM guest_remote_grants WHERE guest_access_id=?',(target,)).rowcount
                        # End the active lease in the same transaction as revocation.
                        self.control._current(db,now)
                elif enabled:
                    changed=db.execute('INSERT OR IGNORE INTO guest_permissions VALUES (?,?)',(target,permission)).rowcount
                else:
                    changed=db.execute('DELETE FROM guest_permissions WHERE guest_access_id=? AND permission=?',(target,permission)).rowcount
                if changed:
                    self.identity.audit(db,actor['account_id'],'GUEST_PERMISSION_GRANT' if enabled else 'GUEST_PERMISSION_REVOKE',target+':'+permission)
            elif action=='revoke':
                if not isinstance(target,str): raise ApiError(400,'INVALID_REQUEST')
                if not db.execute('UPDATE guest_access SET revoked_at=? WHERE id=? AND gathering_id=? AND revoked_at IS NULL',(now,target,gid)).rowcount: raise ApiError(409,'GUEST_CHANGED')
                for row in db.execute("SELECT id FROM sessions WHERE guest_access_id=? AND status='ACTIVE'",(target,)).fetchall():
                    self.identity.end_session(db,row['id'],'REVOKED','HOST_REVOKE',now)
                self.identity.audit(db,actor['account_id'],'GUEST_REVOKE',target)
            elif action=='remove_music':
                if not isinstance(target,str): raise ApiError(400,'INVALID_REQUEST')
                if not db.execute("UPDATE music_requests SET status='REJECTED' WHERE id=? AND gathering_id=? AND status='PENDING'",(target,gid)).rowcount: raise ApiError(409,'MUSIC_CHANGED')
            else: raise ApiError(400,'INVALID_SOCIAL_ACTION')
            return self._snapshot(db,actor)

    def request_access(self,data):
        name=clean(obj(data).get('display_name'),40)
        with self.identity.transaction() as db:
            g=self._open(db); now=self._now()
            if not g: raise ApiError(409,'NO_GATHERING')
            self._expire(db)
            # Bound anonymous requests, no permanent account or remote-control authority.
            if db.execute('SELECT COUNT(*) FROM access_requests WHERE gathering_id=? AND requested_at>?',(g['id'],now-60)).fetchone()[0]>=10:
                raise ApiError(429,'RATE_LIMITED')
            if db.execute('SELECT COUNT(*) FROM access_requests WHERE gathering_id=?',(g['id'],)).fetchone()[0]>=100 or db.execute("SELECT COUNT(*) FROM access_requests WHERE gathering_id=? AND state IN ('PENDING','APPROVED')",(g['id'],)).fetchone()[0]>=20:
                raise ApiError(429,'REQUEST_LIMIT')
            rid=secrets.token_hex(16); handle=secrets.token_urlsafe(32)
            db.execute("INSERT INTO access_requests(id,gathering_id,display_name,handle_verifier,state,requested_at,expires_at) VALUES (?,?,?,?,'PENDING',?,?)",(rid,g['id'],name,verifier(handle),now,now+REQUEST_TTL))
            return {'request_id':rid,'handle':handle,'state':'PENDING'}

    def redeem(self,data):
        data=obj(data); rid=data.get('request_id'); handle=data.get('handle')
        if not all(isinstance(v,str) and 1<=len(v)<=128 for v in (rid,handle)): raise ApiError(400,'INVALID_REQUEST')
        with self.identity.transaction() as db:
            self._expire(db); now=self._now()
            r=db.execute('SELECT * FROM access_requests WHERE id=? AND handle_verifier=?',(rid,verifier(handle))).fetchone()
            if not r: raise ApiError(401,'INVALID_GUEST_REQUEST')
            g=self._open(db)
            if not g or g['id']!=r['gathering_id']: return {'state':'INVALIDATED'}
            if r['state']!='APPROVED': return {'state':r['state']}
            guest=secrets.token_hex(16); sid=secrets.token_hex(16); token=secrets.token_urlsafe(32)
            db.execute('INSERT INTO guest_access(id,request_id,gathering_id,display_name,approved_by,approved_at,expires_at) VALUES (?,?,?,?,?,?,?)',(guest,rid,g['id'],r['display_name'],r['reviewed_by'],now,now+GUEST_TTL))
            db.executemany('INSERT INTO guest_permissions VALUES (?,?)',[(guest,p) for p in ('SUGGEST_MUSIC','VOTE_MUSIC','VIEW_QUEUE')])
            db.execute("INSERT INTO sessions VALUES (?,NULL,NULL,?,?,'ACTIVE',?,?,NULL,NULL)",(sid,guest,verifier(token),now,now+GUEST_TTL))
            db.execute("UPDATE access_requests SET state='REDEEMED' WHERE id=?",(rid,))
            return {'state':'REDEEMED','access_token':token,'display_name':r['display_name']}

    def guest_logout(self,token):
        with self.identity.transaction() as db:
            actor=self._actor(db,token)
            if actor['role']!='GUEST': raise ApiError(403,'FORBIDDEN')
            now=self._now(); self.identity.end_session(db,actor['id'],'SIGNED_OUT','LOGOUT',now)
            db.execute('UPDATE guest_access SET revoked_at=? WHERE id=?',(now,actor['guest_access_id']))

    def music(self, token, data):
        data=obj(data)
        with self.identity.transaction() as db:
            a=self._actor(db,token); g=self._require_open(db,data); gid=g['id']; now=self._now()
            if not g['party_mode_enabled']: raise ApiError(409,'PARTY_DISABLED')
            action=data.get('action')
            if a['role']=='GUEST':
                permission={'suggest':'SUGGEST_MUSIC','vote':'VOTE_MUSIC'}.get(action)
                if not db.execute('SELECT 1 FROM guest_permissions WHERE guest_access_id=? AND permission=?',(a['guest_access_id'],permission)).fetchone(): raise ApiError(403,'FORBIDDEN')
            if action=='suggest':
                title=clean(data.get('title'),100); artist=clean(data.get('artist',''),100,False)
                if db.execute('SELECT COUNT(*) FROM music_requests WHERE gathering_id=?',(gid,)).fetchone()[0]>=100: raise ApiError(429,'MUSIC_LIMIT')
                if db.execute("SELECT 1 FROM music_requests WHERE gathering_id=? AND status='PENDING' AND lower(title)=lower(?) AND lower(COALESCE(artist,''))=lower(?)",(gid,title,artist)).fetchone(): raise ApiError(409,'MUSIC_DUPLICATE')
                db.execute("INSERT INTO music_requests(id,gathering_id,submitter_session_id,title,artist,status,created_at) VALUES (?,?,?,?,?,'PENDING',?)",(secrets.token_hex(16),gid,a['id'],title,artist,now))
            elif action=='vote':
                target=data.get('target_id')
                if not isinstance(target,str) or not db.execute("SELECT 1 FROM music_requests WHERE id=? AND gathering_id=? AND status='PENDING'",(target,gid)).fetchone(): raise ApiError(409,'MUSIC_CHANGED')
                # Idempotent vote, keyed by participant rather than session.
                db.execute('INSERT OR IGNORE INTO votes VALUES (?,?,?,?,?)',(secrets.token_hex(16),target,a['account_id'],a['guest_access_id'],now))
            else: raise ApiError(400,'INVALID_SOCIAL_ACTION')
            return self._snapshot(db,a)

    def guest_action(self, token, data):
        data=obj(data)
        if set(data) != {'gathering_id','action','args'}:
            raise ApiError(400,'INVALID_ACTION')
        # Reuse the protocol's strict validation, without issuing a desktop lease.
        _, action, args = validate_action({'generation':1,'action':data['action'],'args':data['args']})
        permission=GUEST_ACTIONS.get(action)
        with self.identity.transaction() as db:
            actor=self._actor(db,token)
            self._require_open(db,data)
            if actor['role']!='GUEST' or permission is None:
                raise ApiError(403,'FORBIDDEN')
            if action=='app.launch' and args['id'] not in SAFE_APPS:
                raise ApiError(403,'FORBIDDEN')
            if permission not in self._permissions(db,actor['guest_access_id']):
                raise ApiError(403,'FORBIDDEN')
            # Never bypass a permanent controller. Serialized with normal dispatch,
            # acquisition, permission updates, revocation and gathering termination.
            if self.control._current(db,self._now()) is not None:
                raise ApiError(409,'CONTROL_BUSY')
            now=self.monotonic()
            if self.last_guest_action is not None and now-self.last_guest_action<0.5:
                raise ApiError(429,'RATE_LIMITED')
            self.last_guest_action=now
            self.adapter.dispatch(action,args)
            return self._snapshot(db,actor)
