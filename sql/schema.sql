PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS intake (
 id TEXT PRIMARY KEY, category TEXT NOT NULL, created_at INTEGER NOT NULL,
 needs_review INTEGER NOT NULL CHECK(needs_review IN (0,1))
);
CREATE TABLE IF NOT EXISTS tickets (
 id TEXT PRIMARY KEY REFERENCES intake(id), owner TEXT,
 state TEXT NOT NULL CHECK(state IN ('review','assigned','in_progress','done')),
 updated_at INTEGER NOT NULL, version INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS audit (
 seq INTEGER PRIMARY KEY, ticket_id TEXT NOT NULL REFERENCES tickets(id),
 actor TEXT NOT NULL, action TEXT NOT NULL, before_value TEXT, after_value TEXT,
 at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox (
 id INTEGER PRIMARY KEY, ticket_id TEXT NOT NULL REFERENCES tickets(id),
 channel TEXT NOT NULL CHECK(channel IN ('email','teams')),
 event_key TEXT NOT NULL UNIQUE,
 state TEXT NOT NULL CHECK(state IN ('pending','failed','sent')),
 attempts INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS intake_time ON intake(created_at);
CREATE INDEX IF NOT EXISTS tickets_owner_state ON tickets(owner,state);
CREATE INDEX IF NOT EXISTS outbox_state ON outbox(state);
