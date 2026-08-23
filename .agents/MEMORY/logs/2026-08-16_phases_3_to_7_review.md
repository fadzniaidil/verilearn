# Phases 3–7 delegated review and verification

## Scope and delegation

- Phase 3: academic reference crawler and citation verification.
- Phase 4: rubric scoring and risk routing.
- Phase 5: expert HITL review and final decisions.
- Phase 6: student feedback and supervisor-facing usefulness.
- Phase 7: expert-decision improvement loop.

Each phase received a separate delegated review. A further delegated audit traced the
cross-phase lifecycle and the root agent reviewed the combined changes and regression suite.

## Material changes

- Removed fabricated fallback papers from optional Scopus, IEEE, and Google Scholar
  connectors; missing keys and failures now disable the source or retain retryable evidence.
- Added source provenance for invalid/error DOI results and focused crawler regressions.
- Clarified conflict-driven routing and displayed criterion scores, confidence, and routing.
- Locked final expert decisions, rejected duplicates/blank required comments, and exposed
  read-only decision history and routing overrides.
- Made student feedback specific to DOI/year conflicts and rendered all issues, evidence,
  suggestions, status, and dates.
- Added migration `018_learning_policy_applications.sql` and a conservative, versioned
  learning policy that can only prioritize existing human-review work.
- Expanded the supervisor dashboard with completed decisions, outcomes, confidence by
  outcome, and common citation issues.

## Verification

- Phase-focused backend tests were run by each delegated reviewer.
- Full backend regression, frontend build, frontend lint, migration application, Docker
  health, and diff validation were run after integration.

## Remaining risks

- MVP authentication does not enforce production-grade endpoint authorization. Review
  identity can be supplied by the caller, and feedback/dashboard IDs are queryable. This
  must be replaced by authenticated server-side identity and assignment checks before use
  with real student data.
- The expert dataset omits names/emails but retains linkable submission IDs.
- Venue comparison awaits extracted venue data; relevance remains a coverage proxy until
  claim-evidence analysis exists.
- The learning loop is a conservative priority policy, not model retraining. Crawler source
  weights and rubric weights remain unchanged.
