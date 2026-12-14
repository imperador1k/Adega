"""Exclusive control leases for permanent accounts, development slice.

No desktop effects. Database transactions serialize identity and lease changes.
An eventual input executor must fence validation AND dispatch together.
"""
import secrets
from .identity import ApiError

LEASE_TTL = 30
HEARTBEAT_INTERVAL = 10


class ControlManager:
    def __init__(self, identity):
        self.identity = identity

    def _end(self, db, lease, now, reason, actor=None):
        db.execute('UPDATE control_leases SET ended_at=?,end_reason=? WHERE generation=? AND ended_at IS NULL',
                   (max(now, lease['granted_at']), reason, lease['generation']))
        self.identity.audit(db, actor, 'CONTROL_' + reason, lease['id'])

    def _current(self, db, now):
        self.identity.expire(db, now)
        lease = db.execute('''SELECT l.*, s.status AS session_status, s.expires_at AS session_expires,
                                  a.role, a.status AS account_status, d.revoked_at
                              FROM control_leases l JOIN sessions s ON s.id=l.session_id
                              LEFT JOIN accounts a ON a.id=s.account_id
                              LEFT JOIN devices d ON d.id=s.device_id AND d.account_id=a.id
                              WHERE l.ended_at IS NULL''').fetchone()
        if lease is None:
            return None
        if (lease['session_status'] != 'ACTIVE' or lease['session_expires'] <= now
                or lease['role'] not in ('OWNER', 'ADMIN') or lease['account_status'] != 'ACTIVE'
                or lease['revoked_at'] is not None):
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
            user = self.identity.authenticated(db, token)
            return self._view(self._current(db, int(self.identity.clock())), user['id'])

    def acquire(self, token):
        with self.identity.transaction() as db:
            user = self.identity.authenticated(db, token)
            now = int(self.identity.clock())
            if user['expires_at'] <= now:
                raise ApiError(401, 'UNAUTHENTICATED')
            lease = self._current(db, now)
            if lease is not None:
                if lease['session_id'] == user['id']:
                    return self._view(lease, user['id'])
                if user['role'] != 'OWNER' or lease['role'] != 'ADMIN':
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
        user = self.identity.authenticated(db, token)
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
