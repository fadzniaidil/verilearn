CREATE TABLE IF NOT EXISTS schema_migrations (
  version TEXT PRIMARY KEY,
  applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  role TEXT NOT NULL CHECK (role IN ('student', 'supervisor', 'admin')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS users_email_idx ON users (email);
CREATE INDEX IF NOT EXISTS users_role_idx ON users (role);

CREATE TABLE IF NOT EXISTS submissions (
  id TEXT PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES users(id),
  supervisor_id TEXT NULL REFERENCES users(id),
  title TEXT NOT NULL,
  programme TEXT NULL,
  status TEXT NOT NULL CHECK (
    status IN (
      'draft',
      'uploaded',
      'analyzing',
      'review_required',
      'approved',
      'rejected',
      'revision_required'
    )
  ),
  current_version_id TEXT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS submissions_student_id_idx ON submissions (student_id);
CREATE INDEX IF NOT EXISTS submissions_supervisor_id_idx ON submissions (supervisor_id);
CREATE INDEX IF NOT EXISTS submissions_status_idx ON submissions (status);
CREATE INDEX IF NOT EXISTS submissions_created_at_idx ON submissions (created_at);

CREATE TABLE IF NOT EXISTS thesis_versions (
  id TEXT PRIMARY KEY,
  submission_id TEXT NOT NULL REFERENCES submissions(id),
  version_number INTEGER NOT NULL,
  original_filename TEXT NOT NULL,
  file_path TEXT NOT NULL,
  file_mime_type TEXT NULL,
  file_size_bytes INTEGER NULL,
  upload_status TEXT NOT NULL CHECK (upload_status IN ('uploaded', 'failed', 'processing')),
  uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_by TEXT NULL REFERENCES users(id),
  UNIQUE (submission_id, version_number)
);

CREATE INDEX IF NOT EXISTS thesis_versions_submission_id_idx ON thesis_versions (submission_id);
CREATE INDEX IF NOT EXISTS thesis_versions_uploaded_at_idx ON thesis_versions (uploaded_at);

CREATE TABLE IF NOT EXISTS audit_events (
  id TEXT PRIMARY KEY,
  actor_user_id TEXT NULL REFERENCES users(id),
  entity_type TEXT NOT NULL,
  entity_id TEXT NOT NULL,
  action TEXT NOT NULL,
  details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS audit_events_entity_idx ON audit_events (entity_type, entity_id);
CREATE INDEX IF NOT EXISTS audit_events_actor_user_id_idx ON audit_events (actor_user_id);
CREATE INDEX IF NOT EXISTS audit_events_created_at_idx ON audit_events (created_at);
CREATE INDEX IF NOT EXISTS audit_events_action_idx ON audit_events (action);

