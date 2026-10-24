-- Each run of the Second Brain vault's own CLI started from VERILEARN.
--
-- VERILEARN never writes vault files itself; it may run the vault's
-- `vault_manager.py` (import-staged, audit, validate, sync), and every such run
-- is recorded here with who asked, when, how it ended and the tail of its
-- output, so a change to the shared evidence base is always attributable.
CREATE TABLE IF NOT EXISTS vault_tool_runs (
  id TEXT PRIMARY KEY,
  command TEXT NOT NULL CHECK (command IN ('import-staged', 'audit', 'validate', 'sync')),
  requested_by_user_id TEXT NOT NULL REFERENCES users(id),
  status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'succeeded', 'failed')),
  exit_code INTEGER NULL,
  output_tail TEXT NULL,
  summary_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  started_at TIMESTAMPTZ NULL,
  finished_at TIMESTAMPTZ NULL
);

CREATE INDEX IF NOT EXISTS vault_tool_runs_created_idx ON vault_tool_runs (created_at DESC);

-- One vault run at a time: two imports would race on the same manifests, and
-- sync rewrites index files an import is also writing.
CREATE UNIQUE INDEX IF NOT EXISTS vault_tool_runs_one_active_idx
  ON vault_tool_runs ((true)) WHERE status IN ('queued', 'running');
