# Ingested-paper grounded hallucination analysis

## Changed files

- `backend/app/services/claims/grounding.py`
- `backend/app/services/claims/analysis.py`
- `backend/app/services/claims/ai_provider.py`
- `backend/app/tests/test_claim_grounding.py`
- `backend/app/tests/test_claim_ai_provider.py`
- `backend/app/tests/test_claim_analysis.py`
- `backend/app/tests/test_submissions.py`
- `frontend/src/api/submissions.ts`
- `frontend/src/components/ReviewDetailPanel.tsx`
- `ARCHITECTURE.md`, `docs/project-plan.md`, `MEMORY.md`

## What changed

Added ingestion-first retrieval over extracted research-library Markdown. Exact reference/DOI
links receive priority, followed by bounded lexical retrieval across non-rejected ingested
papers. OpenAI or Claude is called only when relevant excerpts exist. Structured AI output
must cite supplied evidence IDs; invalid citations, conflicts, low confidence, and missing
evidence all route to human review. Absence of evidence is labelled unverified, not hallucinated.
Supervisors can expand the retrieved excerpts and see grounded AI failure mode/confidence.

## Verification

- Focused backend claim, provider, grounding, and scoring tests: 39 passed.
- Frontend production build passed.
- The claim integration expectation was updated to enforce unverified status when no ingested
  paper content is available.

## Remaining notes

- Current retrieval is deterministic lexical ranking; embeddings/reranking can be added after
  a supervisor-labelled evaluation dataset exists.
- Ingested papers marked rejected are never used as grounding evidence.
