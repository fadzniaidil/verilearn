-- AI plausibility assessment for references Crossref could not confirm.
--
-- A missing Crossref record is not proof a source is fabricated: books, local
-- theses, and many proceedings are simply not indexed. This adds a second,
-- independent opinion alongside the Crossref record rather than replacing it,
-- so every reference can carry both verdicts and the audit trail keeps each
-- source's reasoning separate.

ALTER TABLE reference_verifications
  DROP CONSTRAINT IF EXISTS reference_verifications_source_check;

ALTER TABLE reference_verifications
  ADD CONSTRAINT reference_verifications_source_check
  CHECK (source IN ('crossref', 'ai_plausibility'));

ALTER TABLE reference_verifications
  DROP CONSTRAINT IF EXISTS reference_verifications_status_check;

ALTER TABLE reference_verifications
  ADD CONSTRAINT reference_verifications_status_check
  CHECK (
    status IN (
      -- Crossref outcomes
      'verified',
      'not_found',
      'uncertain',
      'conflict',
      'lookup_failed',
      -- AI plausibility outcomes. `likely_fabricated` is a routing signal for
      -- human review, never an academic verdict on its own.
      'likely_genuine',
      'likely_fabricated',
      'indeterminate'
    )
  );

CREATE INDEX IF NOT EXISTS reference_verifications_source_status_idx
  ON reference_verifications (source, status);
