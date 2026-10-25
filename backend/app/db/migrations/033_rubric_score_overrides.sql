-- Supervisor corrections to a rubric pre-score.
--
-- The rubric is explicitly a pre-score: it prioritises and explains review work
-- and "is never the final academic mark". But a supervisor who could see it was
-- wrong had no way to say so - they could approve or reject the submission, and
-- the incorrect score stayed on the record as the system's account of the draft.
--
-- This records the correction WITHOUT touching rubric_scores. The original stays
-- exactly as the engine produced it, because:
--
--   * "Never delete or overwrite prior analysis records" is a cross-cutting rule
--     of this project, and a score is an analysis record;
--   * the gap between what the engine scored and what the expert scored is the
--     measurement - overwriting the original would destroy the very signal that
--     makes rubric weights improvable.
--
-- An override corrects the record shown to humans. It deliberately does NOT
-- re-run routing: re-deriving a risk band from an override would let a
-- correction quietly auto-approve a draft, and auto-approval must never widen
-- through a side door.

CREATE TABLE IF NOT EXISTS rubric_score_overrides (
  id TEXT PRIMARY KEY,
  rubric_score_id TEXT NOT NULL REFERENCES rubric_scores(id) ON DELETE CASCADE,
  expert_decision_id TEXT REFERENCES expert_decisions(id) ON DELETE SET NULL,
  supervisor_id TEXT REFERENCES users(id) ON DELETE SET NULL,

  -- Same 0-5 range and 0-20 total as the engine's own score, enforced the same
  -- way migration 016 enforces it for rubric_scores.
  existence_score INTEGER NOT NULL CHECK (existence_score BETWEEN 0 AND 5),
  credibility_score INTEGER NOT NULL CHECK (credibility_score BETWEEN 0 AND 5),
  relevance_score INTEGER NOT NULL CHECK (relevance_score BETWEEN 0 AND 5),
  accuracy_score INTEGER NOT NULL CHECK (accuracy_score BETWEEN 0 AND 5),
  total_score INTEGER NOT NULL CHECK (total_score BETWEEN 0 AND 20),

  -- Required. A correction without a stated reason is not auditable, and this
  -- record may be read in an appeal.
  reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  CONSTRAINT rubric_score_overrides_total_matches_criteria
    CHECK (total_score = existence_score + credibility_score + relevance_score + accuracy_score)
);

CREATE INDEX IF NOT EXISTS rubric_score_overrides_rubric_score_id_idx
  ON rubric_score_overrides (rubric_score_id);

CREATE INDEX IF NOT EXISTS rubric_score_overrides_created_at_idx
  ON rubric_score_overrides (created_at);
