"""Exclusive control leases for permanent accounts, development slice.

No desktop effects. Database transactions serialize identity and lease changes.
An eventual input executor must fence validation AND dispatch together.
"""
import secrets
from .identity import ApiError, verifier

LEASE_TTL = 30
HEARTBEAT_INTERVAL = 10


GUEST_REMOTE = 'REMOTE_CONTROL'


def enable_guest_remote(identity):
    # Additive, idempotent extension; existing permission CHECK stays unchanged.
    # Only the dedicated kiosk entrypoint calls this in production.
    with identity.transaction() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS guest_remote_grants (
            guest_access_id TEXT PRIMARY KEY NOT NULL REFERENCES guest_access(id))""")
    identity.guest_remote_enabled = True


class ControlManager:
    def __init__(self, identity):
        self.identity = identity

    def _actor(self, db, token):
        try:
            return self.identity.authenticated(db, token)
        except ApiError as exc:
            if exc.code != 'UNAUTHENTICATED' or not getattr(self.identity, 'guest_remote_enabled', False):
                raise
        if not isinstance(token, str) or not 1 <= len(token) <= 128:
            raise ApiError(401, 'UNAUTHENTICATED')
        now = int(self.identity.clock())
        row = db.execute("""SELECT s.*, 'GUEST' AS role, ga.display_name
            FROM sessions s JOIN guest_access ga ON ga.id=s.guest_access_id
            JOIN gatherings g ON g.id=ga.gathering_id
            WHERE s.token_verifier=? AND s.status='ACTIVE' AND s.expires_at>?
            AND ga.revoked_at IS NULL AND (ga.expires_at IS NULL OR ga.expires_at>?)
            AND g.ended_at IS NULL""", (verifier(token), now, now)).fetchone()
        if row is None:
            raise ApiError(401, 'UNAUTHENTICATED')
        if not db.execute('SELECT 1 FROM guest_remote_grants WHERE guest_access_id=?', (row['guest_access_id'],)).fetchone():
            raise ApiError(403, 'FORBIDDEN')
        return row

    def _end(self, db, lease, now, reason, actor=None):
        db.execute('UPDATE control_leases SET ended_at=?,end_reason=? WHERE generation=? AND ended_at IS NULL',
                   (max(now, lease['granted_at']), reason, lease['generation']))
        self.identity.audit(db, actor, 'CONTROL_' + reason, lease['id'])

    def _current(self, db, now):
        self.identity.expire(db, now)
        lease = db.execute('''SELECT l.*, s.status AS session_status, s.expires_at AS session_expires,
                                  CASE WHEN s.guest_access_id IS NOT NULL THEN 'GUEST' ELSE a.role END AS role, a.status AS account_status, d.revoked_at, s.guest_access_id
                              FROM control_leases l JOIN sessions s ON s.id=l.session_id
                              LEFT JOIN accounts a ON a.id=s.account_id
                              LEFT JOIN devices d ON d.id=s.device_id AND d.account_id=a.id
                              WHERE l.ended_at IS NULL''').fetchone()
        if lease is None:
            return None
        if lease['role'] == 'GUEST':
            eligible = getattr(self.identity, 'guest_remote_enabled', False) and db.execute("""SELECT 1
                FROM guest_remote_grants r JOIN guest_access ga ON ga.id=r.guest_access_id
                JOIN gatherings g ON g.id=ga.gathering_id WHERE ga.id=?
                AND ga.revoked_at IS NULL AND (ga.expires_at IS NULL OR ga.expires_at>?)
                AND g.ended_at IS NULL""", (lease['guest_access_id'], now)).fetchone() is not None
        else:
            eligible = (lease['role'] in ('OWNER','ADMIN') and lease['account_status'] == 'ACTIVE'
                        and lease['revoked_at'] is None)
        if lease['session_status'] != 'ACTIVE' or lease['session_expires'] <= now or not eligible:
            self._end(db, lease, now, 'INVALID_SESSION')
            return None
        if lease['deadline'] <= now:
            self._end(db, lease, now, 'TIMEOUT')
            return None
        return lease

    @staticmethod
    def _view(lease, sid):
        return {'controller': None, 'in_control': False, 'heartbeat_interval': HEARTBEAT_INTERVAL} if lease is None else {
            'controller': {'role': lease['role'], 'generation': lease['generation'], 'deadline': lease['deadline']},
            'in_control': lease['session_id'] == sid, 'heartbeat_interval': HEARTBEAT_INTERVAL}

    def status(self, token):
        with self.identity.transaction() as db:
            user = self._actor(db, token)
            return self._view(self._current(db, int(self.identity.clock())), user['id'])

    def acquire(self, token):
        with self.identity.transaction() as db:
            user = self._actor(db, token)
            now = int(self.identity.clock())
            if user['expires_at'] <= now:
                raise ApiError(401, 'UNAUTHENTICATED')
            lease = self._current(db, now)
            if lease is not None:
                if lease['session_id'] == user['id']:
                    return self._view(lease, user['id'])
                if {'GUEST':0,'ADMIN':1,'OWNER':2}[user['role']] <= {'GUEST':0,'ADMIN':1,'OWNER':2}[lease['role']]:
                    raise ApiError(409, 'CONTROL_BUSY')
                self._end(db, lease, now, 'PREEMPTED', user['account_id'])
            lid = secrets.token_hex(16)
            deadline = min(now + LEASE_TTL, user['expires_at'])
            db.execute('INSERT INTO control_leases(id,session_id,granted_at,deadline) VALUES (?,?,?,?)',
                       (lid, user['id'], now, deadline))
            self.identity.audit(db, user['account_id'], 'CONTROL_ACQUIRED', lid)
            return self._view(self._current(db, now), user['id'])

    @staticmethod
    def _generation(data):
        if not isinstance(data, dict) or set(data) != {'generation'} or type(data['generation']) is not int or not 1 <= data['generation'] <= 2**63-1:
            raise ApiError(400, 'INVALID_GENERATION')
        return data['generation']

    def _require(self, db, token, generation):
        # For use only inside the same serialized operation. Not a dispatch permit.
        user = self._actor(db, token)
        now = int(self.identity.clock())
        if user['expires_at'] <= now:
            raise ApiError(401, 'UNAUTHENTICATED')
        lease = self._current(db, now)
        if lease is None or lease['session_id'] != user['id'] or lease['generation'] != generation:
            raise ApiError(409, 'STALE_CONTROL')
        return user, lease, now

    def heartbeat(self, token, data):
        generation = self._generation(data)
        with self.identity.transaction() as db:
            user, lease, now = self._require(db, token, generation)
            deadline = min(now + LEASE_TTL, user['expires_at'])
            db.execute('UPDATE control_leases SET deadline=? WHERE generation=?', (deadline, generation))
            return self._view(self._current(db, now), user['id'])

    def release(self, token, data):
        generation = self._generation(data)
        with self.identity.transaction() as db:
            user, lease, now = self._require(db, token, generation)
            self._end(db, lease, now, 'RELEASED', user['account_id'])
            return self._view(None, user['id'])

    def reset_on_startup(self):
        # Call once at process startup, not per request. No input adapter yet.
        with self.identity.transaction() as db:
            now = int(self.identity.clock())
            lease = db.execute('SELECT * FROM control_leases WHERE ended_at IS NULL').fetchone()
            if lease is not None:
                self._end(db, lease, now, 'SERVER_RESTART')
