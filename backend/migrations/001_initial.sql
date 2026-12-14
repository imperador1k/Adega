-- ADEGA design baseline; apply to a new database only.
PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;
CREATE TABLE accounts (
 id TEXT PRIMARY KEY NOT NULL, display_name TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('OWNER','ADMIN')),
 password_hash TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('ACTIVE','DISABLED')),
 created_at INTEGER NOT NULL,
 CHECK(role <> 'OWNER' OR status = 'ACTIVE')
);
CREATE UNIQUE INDEX one_owner ON accounts(role) WHERE role='OWNER';
CREATE TRIGGER protect_owner_delete BEFORE DELETE ON accounts WHEN OLD.role='OWNER'
BEGIN SELECT RAISE(ABORT,'owner protected'); END;
CREATE TRIGGER protect_owner_role BEFORE UPDATE OF role ON accounts WHEN OLD.role='OWNER' AND NEW.role<>'OWNER'
BEGIN SELECT RAISE(ABORT,'owner protected'); END;
CREATE TABLE devices (
 id TEXT PRIMARY KEY NOT NULL, account_id TEXT NOT NULL REFERENCES accounts(id),
 label TEXT NOT NULL, credential_verifier TEXT NOT NULL UNIQUE,
 registered_at INTEGER NOT NULL, revoked_at INTEGER,
 UNIQUE(id,account_id)
);
CREATE TABLE gatherings (
 id TEXT PRIMARY KEY NOT NULL, title TEXT NOT NULL, created_by TEXT NOT NULL REFERENCES accounts(id),
 started_at INTEGER NOT NULL, ended_at INTEGER, party_mode_enabled INTEGER NOT NULL DEFAULT 0 CHECK(party_mode_enabled IN (0,1)),
 CHECK(ended_at IS NULL OR (ended_at>=started_at AND party_mode_enabled=0))
);
CREATE UNIQUE INDEX one_open_gathering ON gatherings((1)) WHERE ended_at IS NULL;
CREATE TABLE access_requests (
 id TEXT PRIMARY KEY NOT NULL, gathering_id TEXT NOT NULL REFERENCES gatherings(id), display_name TEXT NOT NULL,
 handle_verifier TEXT NOT NULL UNIQUE, state TEXT NOT NULL CHECK(state IN ('PENDING','APPROVED','REDEEMED','REJECTED','EXPIRED','INVALIDATED')),
 requested_at INTEGER NOT NULL, expires_at INTEGER NOT NULL CHECK(expires_at>requested_at),
 reviewed_by TEXT REFERENCES accounts(id), UNIQUE(id,gathering_id)
);
CREATE TABLE guest_access (
 id TEXT PRIMARY KEY NOT NULL, request_id TEXT NOT NULL UNIQUE, gathering_id TEXT NOT NULL,
 display_name TEXT NOT NULL, approved_by TEXT NOT NULL REFERENCES accounts(id), approved_at INTEGER NOT NULL,
 expires_at INTEGER CHECK(expires_at IS NULL OR expires_at>approved_at), revoked_at INTEGER,
 FOREIGN KEY(request_id,gathering_id) REFERENCES access_requests(id,gathering_id),
 FOREIGN KEY(gathering_id) REFERENCES gatherings(id)
);
CREATE TABLE guest_permissions (
 guest_access_id TEXT NOT NULL REFERENCES guest_access(id), permission TEXT NOT NULL CHECK(permission IN ('SUGGEST_MUSIC','VOTE_MUSIC','VIEW_QUEUE','VOLUME','PLAYBACK','LAUNCH_SAFE_APP')),
 PRIMARY KEY(guest_access_id,permission)
);
CREATE TABLE sessions (
 id TEXT PRIMARY KEY NOT NULL, account_id TEXT REFERENCES accounts(id), device_id TEXT, guest_access_id TEXT REFERENCES guest_access(id),
 token_verifier TEXT NOT NULL UNIQUE, status TEXT NOT NULL CHECK(status IN ('ACTIVE','REVOKED','EXPIRED','SIGNED_OUT')),
 issued_at INTEGER NOT NULL, expires_at INTEGER NOT NULL CHECK(expires_at>issued_at), ended_at INTEGER, reason TEXT,
 CHECK((account_id IS NOT NULL AND device_id IS NOT NULL AND guest_access_id IS NULL) OR (account_id IS NULL AND device_id IS NULL AND guest_access_id IS NOT NULL)),
 CHECK((status='ACTIVE' AND ended_at IS NULL) OR (status<>'ACTIVE' AND ended_at IS NOT NULL AND ended_at>=issued_at)),
 FOREIGN KEY(device_id,account_id) REFERENCES devices(id,account_id)
);
CREATE UNIQUE INDEX one_account_session ON sessions(account_id) WHERE status='ACTIVE' AND account_id IS NOT NULL;
CREATE UNIQUE INDEX one_guest_session ON sessions(guest_access_id) WHERE status='ACTIVE' AND guest_access_id IS NOT NULL;
CREATE TABLE control_leases (
 generation INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE, session_id TEXT NOT NULL REFERENCES sessions(id),
 granted_at INTEGER NOT NULL, deadline INTEGER NOT NULL CHECK(deadline>granted_at), ended_at INTEGER, end_reason TEXT,
 CHECK((ended_at IS NULL AND end_reason IS NULL) OR (ended_at IS NOT NULL AND ended_at>=granted_at AND end_reason IS NOT NULL))
);
CREATE UNIQUE INDEX one_control_lease ON control_leases((1)) WHERE ended_at IS NULL;
CREATE TRIGGER lease_needs_active_session BEFORE INSERT ON control_leases
WHEN NEW.ended_at IS NULL AND NOT EXISTS(SELECT 1 FROM sessions WHERE id=NEW.session_id AND status='ACTIVE')
BEGIN SELECT RAISE(ABORT,'inactive session'); END;
CREATE TABLE control_requests (
 id TEXT PRIMARY KEY NOT NULL, session_id TEXT NOT NULL REFERENCES sessions(id),
 state TEXT NOT NULL CHECK(state IN ('PENDING','APPROVED','REJECTED','INVALIDATED','EXPIRED')),
 requested_at INTEGER NOT NULL, expires_at INTEGER NOT NULL CHECK(expires_at>requested_at), reviewed_by TEXT REFERENCES accounts(id)
);
CREATE UNIQUE INDEX one_pending_control_request ON control_requests(session_id) WHERE state='PENDING';
CREATE TABLE entertainment_applications (
 id TEXT PRIMARY KEY NOT NULL, label TEXT NOT NULL, enabled INTEGER NOT NULL CHECK(enabled IN (0,1))
);
CREATE TABLE application_actions (
 application_id TEXT NOT NULL REFERENCES entertainment_applications(id), action TEXT NOT NULL,
 guest_safe INTEGER NOT NULL DEFAULT 0 CHECK(guest_safe IN (0,1)), PRIMARY KEY(application_id,action)
);
CREATE TABLE music_requests (
 id TEXT PRIMARY KEY NOT NULL, gathering_id TEXT NOT NULL REFERENCES gatherings(id), submitter_session_id TEXT NOT NULL REFERENCES sessions(id),
 title TEXT NOT NULL, artist TEXT, provider_ref TEXT, status TEXT NOT NULL CHECK(status IN ('PENDING','APPROVED','REJECTED','CANCELLED','PLAYED')),
 created_at INTEGER NOT NULL
);
CREATE TABLE votes (
 id TEXT PRIMARY KEY NOT NULL, request_id TEXT NOT NULL REFERENCES music_requests(id), account_id TEXT REFERENCES accounts(id), guest_access_id TEXT REFERENCES guest_access(id), created_at INTEGER NOT NULL,
 CHECK((account_id IS NOT NULL AND guest_access_id IS NULL) OR (account_id IS NULL AND guest_access_id IS NOT NULL))
);
CREATE UNIQUE INDEX one_account_vote ON votes(request_id,account_id) WHERE account_id IS NOT NULL;
CREATE UNIQUE INDEX one_guest_vote ON votes(request_id,guest_access_id) WHERE guest_access_id IS NOT NULL;
CREATE TABLE audit_events (
 id INTEGER PRIMARY KEY, actor_account_id TEXT REFERENCES accounts(id), actor_guest_access_id TEXT REFERENCES guest_access(id),
 event_type TEXT NOT NULL, target_ref TEXT, outcome TEXT NOT NULL, occurred_at INTEGER NOT NULL,
 CHECK(actor_account_id IS NULL OR actor_guest_access_id IS NULL)
);
CREATE INDEX audit_time ON audit_events(occurred_at);
CREATE INDEX guests_by_gathering ON guest_access(gathering_id);
CREATE INDEX requests_by_gathering ON access_requests(gathering_id,state);
CREATE INDEX music_by_gathering ON music_requests(gathering_id,status);
CREATE INDEX leases_by_session ON control_leases(session_id);
CREATE INDEX devices_by_account ON devices(account_id);
PRAGMA user_version=1;
COMMIT;
