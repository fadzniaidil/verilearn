# Open Questions and Deferred Work

Update as items are resolved; move the resolution into `decisions.md` when it locks something in.

## Known gaps (mirrors `ARCHITECTURE.md`)

- Most pre-existing backend routes still lack authenticated-principal authorization; only the
  knowledge-graph route validates the signed session and scopes by identity.
- Auth is an MVP demo surface, not production identity management.
- No frontend test framework.
- `frontend/src/index.css` has not been migrated to Tailwind.
- ACM Digital Library connector not implemented (no open public API).
- Duplicated `_get_rubric_score` / `_get_risk_assessment` SQL between
  `services/scoring/routing.py` and `services/review/queue.py`.
- Docling is not installed in the Docker image, so PDF conversion records a failure there
  until the `document-conversion` extra is added.

## Deferred by scope

- Model retraining, crawler source weighting, and rubric-weight tuning.
- Advanced inattention pattern detection.
- Full-text semantic entailment and domain-specific factual databases.
- Advanced analytics beyond the supervisor dashboard.

## Open questions

- What institutional access policy should govern coordinator and admin access to thesis text
  graphs? They are currently excluded pending one.
- Should the plan-doc naming (`references`, `reference_lookup_cache`) be reconciled with the
  real table names, or the docs corrected to match the database?
