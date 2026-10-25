-- Remember what the model already said, and what the council already decided.
--
-- Every assessment is a subprocess call that reloads a CLI's full context, so
-- re-checking a draft costs real tokens and real minutes. Nothing about that
-- call is random from the caller's side: the same text, the same provider, the
-- same model and the same prompt version should give the same answer, and
-- asking twice buys nothing.
--
-- The key is a hash of exactly those four things. Change the draft, switch
-- provider, change the model, or revise the prompt, and the key changes with it
-- - so a stale answer can never outlive the thing it was an answer about. That
-- is the half that matters: a cache that returns yesterday's verdict for a
-- prompt that has since been fixed would quietly reintroduce the bug the fix
-- removed.

CREATE TABLE IF NOT EXISTS ai_response_cache (
  cache_key TEXT PRIMARY KEY,
  -- What was being assessed, for reporting and for selective invalidation.
  kind TEXT NOT NULL,
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  prompt_version TEXT NOT NULL,
  -- The model's raw text, stored exactly as returned. Parsing and validation
  -- stay with the caller so a cached hit travels the same code path as a live
  -- one - a cache that skipped validation would be a second, laxer entry point.
  response_text TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_used_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  -- How much this row has saved. Reported to the administrator, because the
  -- cost argument for caching should be visible rather than asserted.
  hit_count INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS ai_response_cache_kind_idx ON ai_response_cache (kind);
CREATE INDEX IF NOT EXISTS ai_response_cache_last_used_idx ON ai_response_cache (last_used_at);


-- A council deliberation, kept whole.
--
-- The council is escalation: it runs only where the ordinary check could not
-- settle a question, and it costs six model calls. Storing only the Chairman's
-- verdict would throw away the disagreement that justified escalating, so each
-- member's response is kept beside it - that record is what a supervisor reads
-- when deciding whether to trust the synthesis.
CREATE TABLE IF NOT EXISTS council_deliberations (
  id TEXT PRIMARY KEY,
  -- What was escalated. Nullable because a deliberation is about a question,
  -- and not every question is tied to a stored reference row.
  submission_id TEXT NULL REFERENCES submissions(id),
  reference_id TEXT NULL REFERENCES document_references(id),
  subject TEXT NOT NULL,
  question TEXT NOT NULL,
  -- Why the ordinary check could not settle it. Recorded so escalation is
  -- auditable rather than mysterious.
  escalation_reason TEXT NOT NULL,
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  -- [{soul, response}], in the order they were consulted.
  member_responses JSONB NOT NULL DEFAULT '[]'::jsonb,
  chairman_verdict TEXT NULL,
  -- The council advises; it never decides. Kept explicit so no reader mistakes
  -- a verdict for an academic judgement.
  status TEXT NOT NULL DEFAULT 'complete'
    CHECK (status IN ('complete', 'partial', 'failed')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS council_deliberations_submission_idx
  ON council_deliberations (submission_id);
CREATE INDEX IF NOT EXISTS council_deliberations_reference_idx
  ON council_deliberations (reference_id);
