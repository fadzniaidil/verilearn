# VERILEARN improvement roadmap

This is the execution order after the working MVP. The first gate is evidence
quality: no threshold change should be justified by synthetic examples or by
supervisor decisions on routed cases alone.

## 1. Establish a labelled baseline

1. Collect de-identified cases across real document formats and disciplines.
   Preserve the version, parser state, reference source, automated result, and
   an independent human judgement. Include samples the system auto-approved;
   reviewing only queued cases creates selection bias.
2. For each reference, distinguish **exists**, **does not exist**, and
   **unresolved**. Do not label a missing Crossref record as fabricated.
3. Run `uv run python -m app.scripts.evaluate_routing cases.jsonl` from
   `backend/`. The file is local, one JSON object per line:

   ```json
   {"case_id":"case-001","total_score":17,"confidence":0.88,"uncertainty_flags":[],"human_outcome":"approve"}
   ```

   `human_outcome` may be `approve`, `reject`, `revision_required`, or `null`.
   Use pseudonymous case IDs; names, thesis text, titles, contact information,
   and raw references are rejected by the evaluator's field allowlist.
4. Compare threshold candidates by the count of auto-approval disagreements,
   not only the percentage routed to a supervisor. The reported disagreement
   rate is `null` when no auto-approved cases have a human label. Keep the
   current threshold until a representative, independently reviewed sample
   supports a change.

**Exit gate:** Report citation extraction quality by file format, reference
verification false-positive and missed-issue counts, and routing disagreements
with sample sizes. Have a supervisor review the definitions before changing
decision policy.

## 2. Improve explanations and workflow

- Student: show the next action and the reason for each flag in plain language;
  keep unresolved metadata distinct from suspected fabrication.
- Supervisor: show the source record, extracted reference, confidence, rubric,
  and prior version in one review flow. Keep the academic decision explicit.
- Test the full upload → verification → review → feedback → resubmission journey
  with both a student and a supervisor, including empty and failed states.

**Exit gate:** Each participant can complete their main task without interpreting
internal status codes or asking which button to use.

## 3. Harden processing and deployment

- Exercise PDF conversion without Docling, external lookup timeouts, missing
  AI provider, interrupted runs, and repeated scoring. A failed run must leave
  a review-worthy state and a visible recovery action.
- Before real student deployment, replace demo identity with session revocation,
  password recovery or institutional sign-in, and rate limiting. Define data
  retention and operational monitoring for stored thesis versions.

**Exit gate:** No failed verification appears approved, and access checks still
hold after every recovery path.

## 4. Reduce maintenance cost

- Add a small frontend test setup for the student and supervisor task flows.
- Split state and API handlers from `frontend/src/App.tsx` by workflow.
- Consolidate duplicated rubric/risk read queries and gradually retire legacy
  CSS vocabulary as screens are touched.

**Exit gate:** The main journeys have automated regression coverage and each
module has one clear responsibility.
