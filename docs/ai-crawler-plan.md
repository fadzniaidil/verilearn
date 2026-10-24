# AI Paper Crawler for the Second Brain — Plan

Status: phases 1-3 built (search, AI screening, approval, download, staging, Find papers UI). Phase 4 (snowballing) not started. Date: 2026-10-25.
Decisions: supervisors and admins only; topic-only seeding; `import-staged` stays a manual click.

## 1. Goal

A supervisor or admin types a research topic (or picks a thesis), and VERILEARN:

1. uses AI to turn the topic into good search queries,
2. searches the academic sources it already knows,
3. uses AI to screen the results for relevance and explain each pick,
4. shows a shortlist for a human to approve,
5. downloads only the approved, legally open-access PDFs,
6. stages them and runs the vault's own `import-staged`, so they land in the
   Second Brain.

"AI crawler" here means **AI-guided search over scholarly APIs**, not an LLM
browsing arbitrary websites. That keeps every step auditable, legal, cheap, and
inside the rules in `CLAUDE.md`.

## 2. What already exists (reuse, don't rebuild)

| Need | Existing code |
| --- | --- |
| Search sources | `services/references/crawler_sources.py`: Crossref, OpenAlex, Semantic Scholar, arXiv, CORE, DOI registry, Scopus/IEEE/Springer (keyed) |
| Find a legal PDF | `UnpaywallService`, `prefer_full_text_pdf`, `citation_pdf_url`, `classify_full_text_copy` (preprint / author upload / other) |
| Dedupe and merge | `merge_doi_results`, `_deduplicate_papers` in `api/routes/crawler.py` |
| Call the AI | `ai_settings.run_provider_prompt` (Claude/Codex CLI, cached answers, `prompt_version`), gated on `RuntimeAIConfig.is_ready` |
| Structured AI output pattern | `references/ai_plausibility.py` (Pydantic `extra="forbid"`, untrusted-data rule) |
| Stage a PDF and manifest | `second_brain/staging.py` `_write_staged_paper` (size cap, `%PDF` check, DOI and sha256 dedupe, audit event) |
| Check a staged PDF | `second_brain/ai_check.py` (title/metadata consistency) |
| Ingest into vault | `second_brain/vault_cli.py` `queue_run("import-staged")` + `execute_run` in background, `sync_import_results` |

About 70% of the pipeline is already there. The new work is the **job and
candidate layer**, the **two AI prompts**, and the **review UI**.

## 3. Flow

```
Topic / thesis ──► [AI] query planner ──► search sources (parallel, rate-limited)
                                              │
                                              ▼
                                  dedupe by DOI / title ──► Unpaywall OA lookup
                                              │
                                              ▼
                       [AI] relevance screener (title + abstract only)
                                              │
                                              ▼
                     Shortlist in UI ──► human approves / rejects   ◄── HITL gate
                                              │
                                              ▼
              download approved OA PDFs ──► _write_staged_paper ──► ai_check
                                              │
                                              ▼
                       queue vault `import-staged` ──► sync_import_results
```

Nothing is downloaded before a human approves it. That keeps the existing rule
in `staging.py`: "Nothing is downloaded automatically."

## 4. The AI's two jobs

**4.1 Query planner** (`prompt_version = "crawl-query-plan-v1"`)
- Input: topic text, optional keywords, year range, optional seed references
  (metadata only).
- Output (strict JSON): 3–6 queries, each with a purpose (core concept,
  synonym, method, application, survey), plus suggested must-have and
  exclude terms.
- Falls back to using the topic text as a single query when AI is not ready.

**4.2 Relevance screener** (`prompt_version = "crawl-relevance-v1"`)
- Input: the topic plus batches of about 20 candidates (title, abstract,
  venue, year, citation count).
- Output per candidate:
  - `relevance`: `high`, `medium`, `low` or `off_topic`
  - `confidence` (0–1)
  - `reason` (≤300 chars)
  - `paper_type`: `survey`, `empirical`, `method`, `position` or `other`
- Rules: judge only from the supplied text, treat every string as untrusted
  data, and say `low` with low confidence when the abstract is missing.
- The AI **ranks and explains**; it never approves. A human decides.

**Privacy:** only the topic text and public paper metadata go to the AI. When
a job is seeded from a thesis, only reference metadata is sent, never thesis
body text (same rule as `ai_plausibility._build_item`).

## 5. Data model (migrations 045–046)

**`paper_crawl_jobs`**
- Identity and request: `id`, `topic`, `params_json` (years, sources, limits),
  `seed_submission_id` (nullable), `created_by`.
- Lifecycle: `status` (`queued`, `searching`, `screening`, `ready`,
  `staging`, `done` or `failed`), `query_plan_json`, `error`, timestamps.
- Model provenance: `ai_provider`, `ai_model`.

**`paper_crawl_candidates`**
- Identity: `id`, `job_id`, `doi`, `title`, `authors_json`, `year`, `venue`,
  `abstract`, `source_db`.
- Copy and licence: `oa_pdf_url`, `license`, `oa_status`, `copy_kind`
  (from `classify_full_text_copy`).
- AI screening: `ai_relevance`, `ai_confidence`, `ai_reason`, `paper_type`,
  `prompt_version`.
- Decision: `decision` (`pending`, `approved`, `rejected`, `staged`,
  `skipped_no_oa` or `failed`), `decided_by`, `decided_at`.
- Outcome: `staging_id` (FK to `second_brain_staging`), `error`.
- Constraint: `UNIQUE (job_id, doi)`.

**Alter `second_brain_staging`:**
- Widen the `source_kind` CHECK to include `'ai_crawl'`.
- Add `crawl_candidate_id`. The ledger can then show "found by AI crawl job X,
  approved by Y".

Every decision also writes an `audit_events` row.

## 6. Backend modules and routes

New service package: `services/second_brain/paper_crawl/`
- `planner.py`: query-planner prompt and schema
- `screener.py`: relevance prompt and schema
- `search.py`: fans queries out to the active sources, dedupes, and runs the
  Unpaywall OA lookup. Reuses `crawler_sources` and adds no new HTTP clients.
- `jobs.py`: job lifecycle, `execute_job(job_id)` in the background, and
  `recover_interrupted_jobs()` at startup (the same pattern as `vault_cli`).
- `stage.py`: downloads approved candidates through `_write_staged_paper`,
  then optionally queues `import-staged`.

Routes (supervisor and admin only, under `/api/second-brain`):

| Route | Purpose |
| --- | --- |
| `POST /crawl-jobs` | Start a job (topic, years, limits, optional `seed_submission_id`) |
| `GET /crawl-jobs`, `GET /crawl-jobs/{id}` | Job list and job detail with candidates |
| `POST /crawl-jobs/{id}/decisions` | Batch approve or reject candidate ids |
| `POST /crawl-jobs/{id}/stage` | Download approved candidates, stage them, and optionally start `import-staged` |

**Guardrails** (configurable in `config.py`):
- Max 6 queries per job.
- Max 60 candidates screened per job.
- Max 25 downloads per job.
- Per-source rate limits; polite `User-Agent` with a contact email
  (Unpaywall and OpenAlex require one).
- One running job per user.
- Reuse the vault lock (`VaultRunBusy`) so only one import runs at a time.

## 7. Legal and integrity rules (non-negotiable)

- Download **only** open-access copies found through Unpaywall, OpenAlex,
  arXiv, CORE, or a publisher's `citation_pdf_url`.
- Never use shadow libraries (Sci-Hub, LibGen and similar), never bypass
  paywalls or logins, and never scrape Google Scholar result pages.
- Paywalled papers stay in the shortlist as `skipped_no_oa` with the note
  "obtain through the library". The supervisor can then upload the PDF by
  hand through the existing upload route.
- Show `copy_kind` (preprint or author upload) so nobody mistakes it for the
  version of record.
- VERILEARN still never writes into the vault. Ingestion is always the vault's
  own `import-staged`.

## 8. Frontend

Add a **"Find papers"** tab on `SecondBrainPage.tsx`:
1. **Form:** topic, year range, source checkboxes, and "seed from thesis"
   (optional).
2. **Job progress:** the status steps (searching, screening, ready).
3. **Candidate table:**
   - Columns: title, year, venue, AI relevance badge with reason on hover,
     OA status and copy kind.
   - Filters: "high only" and "has PDF".
   - Checkboxes, with **Approve** and **Reject** buttons.
4. **"Stage & import approved"** button, then a link to the vault run log.

The API client goes in `frontend/src/api/paperCrawl.ts`, and the types in
`src/types/`.

## 9. Phases

| Phase | Delivers | Done when |
| --- | --- | --- |
| **1. Search + AI screening** | Migrations, planner, screener, search, job routes, tests | A job returns a ranked shortlist with reasons; nothing downloads |
| **2. Approval + staging** | Decisions route, staging, `ai_crawl` source kind, ledger link | Approved OA papers appear in `second_brain_staging` with provenance |
| **3. Vault ingest** | Optional auto `import-staged`, result sync, UI tab | A topic leads to approved papers that end up as vault notes |
| **4. (Later) Snowballing** | Follow OpenAlex `referenced_works` and `cited_by` from approved papers, one hop, capped | "More like these" button |

**Tests per phase:**
- Schema validation, including rejecting AI output with extra fields.
- Fallback when AI is not ready.
- Dedupe by DOI and hash.
- Never downloading without approval.
- Paywalled papers marked `skipped_no_oa`.
- Role authorization.
- Recovery of interrupted jobs.

Sources and the AI CLI are mocked in tests, as the existing tests already do.

**Docs to update in the same change:**
- `ARCHITECTURE.md`: routes, tables and services.
- `CLAUDE.md`: the API table.
- `docs/second-brain-management-plan.md`.
- A dated log in `.agents/MEMORY/logs/`.

## 10. Risks

- **Many papers have no OA copy**, often 40–60% in engineering fields. This
  is expected, and the UI must make the manual-upload path obvious.
- **AI relevance mistakes.** These are mitigated by the human gate, visible
  reasons, and a `prompt_version` for later evaluation.
- **API rate limits or bans** (Semantic Scholar without a key is strict).
  Mitigated by caps, backoff, and caching crawl results.
- **CLI cost and latency.** Screening runs in batches of 20 and reuses cached
  answers via `run_provider_prompt`.

## 11. Decisions needed from the owner

1. Who can run crawl jobs: supervisors and admins (proposed), or students too?
2. After staging, should `import-staged` run automatically, or should a human
   click it?
3. Should Phase 1 include "seed from a thesis's references", or start with
   topic-only?
