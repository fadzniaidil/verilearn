# 2026-08-24 — AI verification: reference fabrication check and a unified stage 02

## Goal

Make stage 02 of the cycle actually perform AI verification, and add a Claude-based,
Second-Brain-grounded check for hallucinated references.

## What already existed

Most of the machinery was present but unreachable. `services/claims/ai_provider.py` already
had a full Claude provider with a `possible_ai_hallucination` failure mode, grounded on
ingested Second Brain papers via `services/claims/grounding.py`. The gaps were elsewhere:

1. Stage 02's button called `/analyze` (DOCX parsing) — the Claude claim analysis sat behind
   a separate, unlabelled endpoint.
2. References had no AI layer at all. Crossref `not_found` could not distinguish a fabricated
   source from a real but unindexed one.
3. `failure_mode` appeared only in one small line of the supervisor panel; students never saw it.
4. No `anthropic_claim_model` default existed.
5. `CLAUDE.md` and `ARCHITECTURE.md` still called claim analysis (2.2) deferred, contradicting
   both the code and their own module table.

## Changed files

New:

- `backend/app/services/references/ai_plausibility.py` — provider client for the fabrication
  check (Claude/OpenAI/Ollama/CLI). The prompt's core instruction is that absence from
  Crossref is *not* evidence of fabrication, and that `indeterminate` is the correct answer
  for most unindexed sources.
- `backend/app/services/verification_run.py` — stage 02 as one ordered run, plus the summary
  the UI reads.
- `backend/app/services/ai_cli.py` — local Claude Code CLI provider (see below).
- `backend/app/schemas/verification.py`, `frontend/src/components/student/HallucinationRiskPanel.tsx`
- `backend/app/db/migrations/027_reference_ai_plausibility.sql` — adds the `ai_plausibility`
  source and the three new statuses.
- `backend/app/db/migrations/028_claude_cli_ai_provider.sql`
- Tests: `test_reference_plausibility.py`, `test_ai_cli_provider.py` (20 new, 138 total).

Changed: `services/references/verification.py` (orchestration + recording),
`services/parsing/documents.py`, `schemas/analysis.py`, `services/claims/{analysis,ai_provider}.py`,
`services/ai_settings.py`, `core/config.py`, `api/routes/submissions.py`, and the frontend
student/supervisor/admin surfaces.

## Design decisions

- **Two records, never one.** An AI assessment is a new `reference_verifications` row with
  `source = 'ai_plausibility'`, stored beside the Crossref row. `ReferenceDetail` gained a
  separate `plausibility_assessment` field; a single "latest per reference" query would have
  let the newer AI row hide the Crossref evidence.
- **Metadata only.** `_build_plausibility_item` is the one place that decides what leaves the
  system: reference metadata, the Crossref outcome, and ingested-paper excerpts. No thesis
  body text, citation context, or student identity. A test asserts its exact key set.
- **`likely_fabricated` never decides anything.** It routes to a supervisor regardless of the
  model's own `requires_human_review` opinion or its confidence, and never rejects.
- **Failure is visible.** Provider failure records every candidate as `indeterminate` with
  `ai_plausibility_unavailable`; an unconfigured provider adds an explicit note and marks the
  stage failed.

## Local Claude Code CLI as a provider

Added at the user's suggestion so the check works without an API key. It runs `claude
--print --output-format json` as a subprocess using the host's signed-in session.

Safety: student-derived text goes on **stdin**, never into argv; `shell=False`; all tools
disallowed (an agentic CLI reading untrusted bibliographies is an injection target); bounded
timeout; output validated against the same Pydantic schema as the HTTP providers.

`RuntimeAIConfig` gained `is_ready`, and every gate moved from `api_key` to it — a key check
would have silently skipped all AI work whenever the CLI provider was selected.

Limits, recorded in `ARCHITECTURE.md`: it needs `claude` installed and signed in **in the
process running the backend**, so it does not work in the Docker backend image. Each call
reloads the CLI's full system context (~48k cache tokens, roughly $0.29 per batch observed),
which is far more expensive per assessment than the API, and it bills the CLI's own account.
Development and demo path, not a deployment one.

## Verification

- 138 backend tests pass; frontend build and lint clean.
- `POST /api/submissions/{id}/verify` run against the real 79-reference thesis in the Docker
  stack: 69 confirmed by Crossref, 10 unconfirmed, 374 claims analysed, routed medium risk.
- Prompt quality tested through the CLI on three hand-built references:
  Kuhn (1962) *Structure of Scientific Revolutions* → `likely_genuine` 0.95 ("books predate
  DOI infrastructure"); a fabricated *Nature Machine Intelligence* article → `likely_fabricated`
  0.85, correctly citing the Elsevier DOI prefix on a Springer Nature journal, an impossible
  issue number, and a 177-page article; a real Malay-language regional journal article →
  `likely_genuine` 0.55. The false-positive guard holds.

## Bugs found and fixed during the work

- `latest_verification` took the newest row for a reference regardless of source, so the AI
  row would have replaced and hidden the Crossref evidence in the UI.
- `references_confirmed` counted verifications on the freshly-parsed document, which has none
  yet — always reported 0. Now read from the verification batch.
- The results panel headline read "No references looked fabricated" and the empty state
  claimed every reference was confirmed, while 10 had never been checked. Both now
  distinguish "checked and clean" from "never checked".

## Remaining risks

- The fabrication check is capped at 60 references per run (`MAX_PLAUSIBILITY_REFERENCES`).
  A longer bibliography leaves the remainder unassessed, and that is not currently reported.
- Second Brain grounding uses term-overlap retrieval, not embeddings, so relevant ingested
  papers can be missed and the assessment falls back to metadata coherence alone.
- Prompt quality was verified on three hand-built cases, not a labelled evaluation set. There
  is no measured false-positive rate.
