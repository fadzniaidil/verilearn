# VERILEARN Architecture

**VERILEARN (AI Learning Cycle): AI Hallucination vs Student Inattention Detection Framework with AI Reference Crawler and Human-in-the-Loop Verification**

This document describes the system **as built**. `docs/project-plan.md` describes what is
intended; this file describes what exists in the repository today, with the concrete files,
routes, and tables that implement each layer.

Layer diagram: `docs/verilearn-architecture-layers.jpeg`.
AI Learning Cycle diagram: `docs/verilearn-ai-learning-cycle.jpeg`.

When the two disagree, this file is wrong and should be corrected — the code is the truth.

## Cycle-to-Layer Map

The six user-facing stages of the VERILEARN AI Learning Cycle map onto the
implementation layers documented below:

| Cycle stage | Implemented by |
| --- | --- |
| 1. Student Submission | Layer 1 — submission and version routes, upload storage. |
| 2. AI Verification | Layer 2.1–2.3 — parsing, citation extraction, claim analysis, and the AI fabrication check on unconfirmed references. Runs as one step via `POST /api/submissions/{id}/verify`. |
| 3. Reference Crawler and Verification | Layer 2.4 — Crossref/OpenAlex/arXiv crawler and verification cache. |
| 4. Risk Routing | Layers 3 and 4 — rubric scoring engine and decision routing. |
| 5. Human (Supervisor) Review | Layer 5 — review queue, expert decisions, audit events. |
| 6. Student Reflection and Revision | Layer 7 — student feedback, revision resubmission as a new version. |

Layer 6 (Data Management and Storage) underlies every stage rather than being a
stage of its own.

## Framework Purpose

Ensure academic integrity by detecting AI hallucinations and student inattention in thesis
writing through a hybrid AI-human approach with automated reference verification.

The system separates two failure modes that look similar in the text but need different
responses:

- **AI hallucination** — fabricated sources, invented metadata, unsupported factual claims.
- **Student inattention** — careless citation behavior, repeated metadata mistakes, issues
  left unrevised across versions.

**The governing rule:** AI classifies risk and recommends. It never issues a final academic
judgement. Medium-risk, high-risk, low-confidence, and conflicting cases must reach a human.

## System Shape

```text
frontend/  React 19 + Vite + Tailwind v4 (TypeScript)   →  /api/*  →  backend/  FastAPI
                                                                          │
                                                              raw SQL (psycopg, no ORM)
                                                                          ▼
                                                                     PostgreSQL
                                                                          ▲
                                                  external: Crossref, OpenAlex, arXiv,
                                                  Unpaywall, Scopus*, IEEE*, Springer*, SerpAPI*
                                                                  (* optional, key-gated)
```

Backend and frontend run independently in development. The backend applies migrations on
startup (`lifespan` → `run_migrations()` in `backend/app/main.py`).

## Layer Map

The seven layers from the diagram, mapped to real code.

### 1. Input Layer

Student uploads a thesis draft; every upload becomes a new version, never an overwrite.
Accepted draft formats are DOCX, PDF, TXT, and Markdown, with a configurable 50 MB default
limit. Empty, oversized, and unsupported uploads return `422` and do not create version
records. A per-submission PostgreSQL advisory lock serializes version-number allocation.

**All four accepted formats are analysed.** DOCX is parsed directly; the other three are
parsed from the Markdown review copy produced at upload
(`docx_parser.parse_markdown`, sharing `parse_paragraphs` with the DOCX path). PDF still
needs the optional Docling extra to convert: without it, conversion fails and the parse is
recorded as `failed` with a `markdown_conversion_unavailable` flag, so a file that could not
be read never looks like a file with nothing wrong. Before this, non-DOCX uploads were
accepted and then recorded as `unsupported_document_format`, which meant a student could
submit a draft that was never actually checked.

| Concern | Implementation |
| --- | --- |
| Submission + version records | `backend/app/services/submissions.py` |
| Upload / version routes | `POST /api/submissions`, `POST /api/submissions/{id}/versions` |
| Markdown review copy | `backend/app/services/parsing/markdown_converter.py` |
| Tables | `submissions`, `thesis_versions` |

DOCX conversion uses the standard `python-docx` runtime dependency. Searchable PDFs use
the `pypdfium2` text layer when at least 85% of pages have readable text; the resulting
review copy is marked `pdf_text_layer_only`, with a missing-page count when applicable.
When a largely scanned originality report precedes a substantial searchable thesis,
the converter can omit that report only after explicit report markers and text-coverage
checks; it records the number of omitted leading pages for supervisor review.
The supervisor evidence-workspace response includes `parser_uncertainty_flags` so the
review screen can show omitted and unreadable page counts beside the extracted evidence.
Analysis carries those warnings into human review because images, scanned pages, and layout
can contain evidence the text layer omits. PDFs below that threshold use the optional Docling `document-conversion` extra
(`uv sync --extra document-conversion`) for layout extraction and OCR. The
`parsing/docling_worker.py` subprocess runs on CPU with a 600-second timeout; PDFs over
100 pages are deferred before OCR starts. Conversion failures are recorded for supervisor
review and can be regenerated later with different configured limits. The worker avoids a
mismatched local CUDA stack and prevents a stalled OCR job from blocking an upload indefinitely.

The text-layer path joins wrapped bibliography lines before parsing, including DOI lines
that follow an entry. It stops at appended requirements and design documents, and the parser
caps a suspiciously long bibliography at 250 entries with an uncertainty flag. Re-parsing
the same version preserves an existing review or expert-decision status.

### 1.1 Role-Aware Access Layer

An MVP login surface for workflow testing — **not** production identity management. Login
sets a signed, HttpOnly, SameSite session cookie.

**Every data route validates that cookie and checks resource scope.** Authentication and
authorization are separate concerns and both are applied: requiring a session alone would
still let any signed-in student read another student's analysis by id.
`backend/app/services/access.py` is the single place the rules live:

| Helper | Grants |
| --- | --- |
| `can_view_submission` | student-own, supervisor-assigned, examiner-routed |
| `can_modify_submission` | student-own or supervisor-assigned (runs analysis) |
| `can_upload_version` | the owning student only — a draft is the student's own work |
| `can_view_student` | the student themselves, or an assigned supervisor |
| `can_view_supervisor` | that supervisor only |
| `can_review_queue_item` | the assigned supervisor, or an examiner |
| `DECISION_ROLES` | `supervisor` — admin, examiner, and coordinator are never decision paths |

Coordinators and admins are deliberately excluded from thesis content; they administer the
system rather than reading student drafts. Denials return `404` rather than `403` wherever
an id is guessable, so a probe cannot confirm that a record exists.

Two identities come from the session and never from the request body: the student who owns a
new submission (`create_submission(..., student_id=...)`) and the supervisor who records a
decision (`create_expert_decision(..., supervisor_id=...)`). An audit trail that can be told
who acted by the request body is not an audit trail.

`app/tests/test_route_authorization.py` holds the matrix — anonymous, wrong principal, right
principal — for every data route.

Roles: student, supervisor, admin, examiner, programme coordinator.
Implemented in `backend/app/services/auth.py`, `backend/app/services/admin.py`,
`POST /api/auth/login`, `POST /api/admin/student-supervisor-assignments`.
Tables: `users`, `student_supervisor_assignments`.

Rules that hold today:

- A student needs an active **main** supervisor before creating a submission.
- A supervisor may have zero assigned students.
- Only supervisors (or explicitly authorized expert roles) record academic decisions.
- Admin, examiner, and coordinator views must never become autonomous decision paths.

**Supervision model** (migration 034). `student_supervisor_assignments` is many-to-many in
both directions — one supervisor carries many students, one student carries many supervisors
— and `role` says which of them holds academic authority:

| | Main supervisor | Co-supervisor |
| --- | --- | --- |
| Read submission, analysis, queue item | yes | yes |
| Record an expert decision | yes | no (`403`) |
| Override a rubric score | yes | no (`403`) |
| Re-run analysis on the draft | yes | no (`404`) |
| Comment on a queue item | yes | yes |

A partial unique index (`student_one_active_main_supervisor_idx`, on `student_id`
`WHERE is_active AND role = 'main'`) makes "exactly one active main supervisor per student" a
database guarantee, not a convention. `POST /api/admin/student-supervisor-assignments` takes
an optional `role`: omitted means main when the student has none and co otherwise, so a later
assignment can never silently displace the supervisor who decides. Asking for `main` while
someone else holds it returns `409` naming them.

`GET /api/admin/student-supervisor-assignments?student_username=` lists every assignment a
student carries, retired ones included — an assignment records who was answerable and when,
and decisions point back through it. `PATCH /api/admin/student-supervisor-assignments/{id}`
takes `role`, `is_active`, or both:

- **Promote** (`role: "main"`) demotes the sitting main to co in the same transaction. This
  is the supported way to move academic authority. The demotion is written first, because
  the unique index is checked per statement.
- **Demote the main alone** → `409`. It would leave nobody able to decide; promote someone
  else instead.
- **Retire the main while co-supervisors remain** → `409`, naming one of them. Advisers must
  never be left without a decider.
- **Retire the last supervisor** is allowed, otherwise removing a student's only supervisor
  would be a dead end.
- Retiring never deletes. A retired row stays listed and can be restored.

Unlike the create route, naming `main` in a PATCH is never refused as a conflict: it is an
unambiguous request. The create route has to be stricter because its `role` can be omitted,
and a default must not move authority.

The admin screen for all of this is `frontend/src/components/admin/SupervisionPanel.tsx`,
built around one student at a time — the question an admin arrives with is "who is answerable
for this person's work". It replaced the older assign-only form on `AdminPage`, which was a
subset of it. API refusals are rendered verbatim because they already name the step that
works.

`submissions.supervisor_id` is the main supervisor **stamped at creation**, and it is the
column every decision authorization reads. Co-supervisors are resolved at read time from the
assignment table, so adding or removing an adviser never rewrites a decided draft's history,
and reassigning a student does not move responsibility for submissions already judged.

One student has many submissions; each submission has one owning student and one main
supervisor. Revisions are versions under the same submission, never new submissions.

### 2. AI Detection and Analysis Layer

| Module | Status | Implementation |
| --- | --- | --- |
| 2.1 Hallucination Detection Engine | MVP — Crossref verification, an AI fabrication check on unconfirmed references, plus deterministic and optional LLM claim-evidence signals | `services/references/{verification,ai_plausibility}.py`, `services/claims/{analysis,ai_provider}.py`, `services/verification_run.py` |
| 2.2 Argument and Claim Analysis | MVP — deterministic extraction/alignment with optional structured LLM assessment | `services/claims/{analysis,ai_provider}.py` |
| 2.3 Citation and Text Processing | Implemented | `services/parsing/{documents,docx_parser,markdown_converter}.py` |
| 2.4 AI Reference Crawler Module | Implemented | `services/references/{crawler_sources,crawler_repository,pdf_downloader,crossref}.py` |
| 2.5 AI Preliminary Risk Classification | Implemented | `services/scoring/routing.py` |

Routes: `POST /api/submissions/{id}/analyze`, `GET /api/submissions/{id}/analysis`,
`POST /api/submissions/{id}/verify` (stage 02 as one run: parse, verify references, assess
unconfirmed references for fabrication, analyse claims, score and route),
`POST /api/submissions/{id}/verify-references`, `POST /api/submissions/{id}/analyze-claims`,
`GET /api/submissions/{id}/claims`.

The same run also starts automatically on upload. `POST /api/submissions/{id}/versions` marks
the new version `queued` and schedules `run_verification_in_background`
(`services/auto_verification.py`) as a FastAPI background task on its own connection, so
the upload returns immediately. `thesis_versions.verification_state` moves
`queued → running → complete | failed` (with `verification_started_at`,
`verification_finished_at`, `verification_error`), and the student UI shows it through
`components/student/VerificationStatus.tsx`. A failed run sets the submission to
`review_required` rather than leaving an unchecked draft looking clean, and on startup
`recover_interrupted_runs` marks rows left `queued`/`running` by a restart as failed.
Disable with `AUTO_VERIFY_ON_UPLOAD=false`.

An unscorable draft (including one with no extracted bibliography) is marked
`review_required` and audited without inventing a rubric score. It remains visible in the
supervisor's assigned-submissions list; the scored review queue requires a risk assessment.
Malformed structured output in a claim AI batch is retried as smaller batches. Any claim
that still cannot be assessed retains its deterministic result and an uncertainty flag.

Tables: `parsed_documents`, `citations`, `document_references`, `reference_verifications`,
`crossref_lookup_cache`, `claim_analysis_runs`, `claims`, `claim_evidence_results`.

#### Reference fabrication check

A reference Crossref cannot confirm is not thereby fabricated — books, theses, regional
journals, and many proceedings are simply unindexed. `services/references/ai_plausibility.py`
asks a separate question of the configured model: *does this work plausibly exist?* It runs
only on references whose latest Crossref status is not `verified`, and answers
`likely_genuine`, `likely_fabricated`, or `indeterminate`, where indeterminate is the
expected answer for most unindexed sources.

What crosses the network is reference metadata, the Crossref outcome, and excerpts from
already-ingested Second Brain papers — never thesis body text, citation context, or student
identity. `_build_plausibility_item` is the single place that decides this, and a test
asserts its exact key set.

Results are stored as `reference_verifications` rows with `source = 'ai_plausibility'`,
alongside — never replacing — the Crossref row.

**Every consumer names the source it wants.** The two rows are written in one
transaction and share a `created_at` to the microsecond, so a lookup that orders
by timestamp alone returns an arbitrary one of them and the same submission can
describe itself differently on consecutive reads. Each "latest verification per
reference" query therefore filters on `source` and carries an `id` tiebreak:

| Consumer | Reads |
| --- | --- |
| `scoring/routing.py` | Crossref; plausibility separately |
| `feedback/student.py` | Crossref, with the plausibility verdict reported beside it |
| `claims/analysis.py` | Crossref — its branching tests `verified` and `conflict`, which no AI row carries |
| `supervisors/evidence_workspace.py` | Crossref, plus `plausibility_status` |
| `versions/comparison.py` | Crossref |
| `second_brain/graph.py` | **both**, as one verification node per source |
| `review/queue.py` (verdict capture) | the AI row, deliberately — it is the assertion being judged |

`app/tests/test_verification_source_isolation.py` covers the pattern rather than
any one instance: it writes both rows with an identical timestamp in both
insertion orders, and again with the AI row strictly newer. `ReferenceDetail` therefore exposes both
`latest_verification` (always Crossref) and `plausibility_assessment`; a single "latest per
reference" query would let the newer AI row hide the Crossref evidence.

#### AI providers

The provider is chosen at runtime in admin settings (`ai_provider_settings`) and reaches
every AI step through one `RuntimeAIConfig`. Gate on `config.is_ready`, never on
`config.api_key` — the CLI provider is fully configured with no key, and a key check
silently skips every AI step when it is selected.

| Provider | Transport | Key | Notes |
| --- | --- | --- | --- |
| `claude_cli` | local subprocess | **none** | Uses the host's signed-in Claude Code session. |
| `codex_cli` | local subprocess | **none** | Uses the host's signed-in Codex session (`CODEX_CLI_PATH`, `CODEX_CLI_MODEL`; migration 036). |

`services/ai_cli.py` runs the CLI provider. Student-derived text is passed on **stdin** and
never interpolated into a shell command; the process is spawned from an argv list with
`shell=False`, all tools are disallowed (an agentic CLI reading untrusted bibliographies is
an injection target), and the call is bounded by a timeout. Output has no schema
enforcement on the wire, so it is validated against the same Pydantic model as the HTTP
providers and rejected when it does not conform.

Its limits are real and it is a development and demo path, not a deployment one. The
`claude` binary must exist and be signed in **in the process running the backend** — the
backend must therefore run on a host with Claude Code installed and signed in. Each call reloads the CLI's full system context, which costs materially more per
assessment than the API, and it bills the CLI's own account rather than a service
credential.

`likely_fabricated` always routes to a supervisor regardless of the model's own
`requires_human_review` opinion or its confidence. It never rejects a submission. When the
provider fails, every candidate is recorded as `indeterminate` with an
`ai_plausibility_unavailable` flag, so a check that did not run stays visible instead of
being mistaken for a clean result.

Claim analysis is local and deterministic: it does not send thesis content to an external
model. It extracts factual, quantitative, causal, and comparative statements; aligns them
with same-paragraph citations, bibliography records, and the latest external verification;
records corroborated/uncertain/conflicting factuality signals; flags conservative possible
contradictions; and calculates evidence-based argument strength. Outputs are immutable per
run and supervisor-visible. They are review evidence, not truth labels or final judgement.

An optional LLM enhancement runs on top, enabled by `AI_CLAIM_ANALYSIS_ENABLED=true` or by
an administrator in the Admin workspace. It sends only each extracted claim and aligned
citation/reference metadata, never the full thesis, and records model/prompt provenance in
the existing evidence JSON. Missing configuration or provider failure preserves the
deterministic analysis. Low-confidence output and AI/deterministic disagreement require human
review; disagreement is stored as conflicting/unverified rather than silently overwriting
evidence. Related settings: `CLAUDE_CLI_PATH`, `CLAUDE_CLI_MODEL`,
`CLAUDE_CLI_TIMEOUT_SECONDS`, `AI_CLAIM_BATCH_SIZE`.

Admin-only routes `GET/PUT /api/admin/ai-settings` expose model and enablement;
`POST /api/admin/ai-settings/test` runs a bounded live call to prove the CLI answers on this
host. Migration 023 adds `ai_provider_settings`; the UI is
`frontend/src/components/admin/AISettingsPanel.tsx`. Configuration changes are audited.

Migration 029 removed the HTTP providers. `ai_provider_settings.provider` is now constrained
to local CLI providers (`claude_cli`, and since migration 036 `codex_cli`), and `encrypted_api_key` was dropped along with `AI_SETTINGS_ENCRYPTION_KEY`:
with no credential to hold, a dormant column of secrets was a liability rather than an
asset. Nothing in the application stores, transmits, or encrypts an AI API key.

Every provider call goes through `run_provider_prompt` (`services/ai_settings.py`), which
reads and writes `ai_response_cache` (migration 037, `services/ai_cache.py`). The key hashes
the input text, provider, model, and prompt version, so changing any of them misses the cache
rather than returning a stale verdict.

`services/council.py` is an escalation path, called from `services/references/verification.py`
only when the ordinary assessment is indeterminate, contradicts the deterministic evidence, or
falls below the confidence floor. It reads five role prompts from the Second Brain vault
(Contrarian, First Principle Thinker, Expansionist, Outsider, Chairman) and stores each
member's response plus the synthesis in `council_deliberations` (migration 037). It is
advisory only: no routing, rubric score, or decision is derived from it.

Claim hallucination analysis is vault-grounded. `services/claims/grounding.py` is a thin
seam over `services/second_brain/vault.py`, which retrieves up to three bounded excerpts
from the Obsidian research vault, prioritizing an exact DOI match to a paper note and then
lexical relevance across that paper's full source text.

#### 2.4 Crawler Sources

Metadata crawling, multi-source search, similarity matching, existence validation.

| Source | Status | Gate |
| --- | --- | --- |
| Crossref / DOI | Primary verifier | none |
| OpenAlex, arXiv, Unpaywall | Supporting (OA discovery, DOI enrichment, full-text resolution) | none |
| Scopus | Optional | `SCOPUS_API_KEY` |
| IEEE Xplore | Optional | `IEEE_XPLORE_API_KEY` |
| Springer Nature | Optional, Meta API | `SPRINGER_API_KEY` |
| Google Scholar | Optional, via SerpAPI | `SERPAPI_API_KEY` |
| CORE | Supporting (repository copies of a DOI, used to find a lawful PDF) | optional `CORE_API_KEY` |
| Semantic Scholar | Supporting (metadata search, submission crawl) | optional `SEMANTIC_SCHOLAR_API_KEY`; keyless calls share a throttled pool and often get HTTP 429 |
| ACM Digital Library | **Planned** — no open public API | — |

Crawler routes: `POST /api/v1/crawl/search`, `GET /api/v1/crawl/doi`,
`POST /api/v1/crawl/download`. Table: `reference_crawler_papers`.

When a submission reference is not confirmed by Crossref, the verification run also
searches Crossref, OpenAlex (all records, not only open access — a paywalled article
still exists), arXiv and Semantic Scholar — plus IEEE Xplore, Springer Nature, Scopus and
Google Scholar when their keys are configured — for a sufficiently similar candidate
(title similarity ≥ 0.72), reading only the latest parse of the current version.
arXiv is fetched with `urllib` and throttled to one request per 3 s: its front end
answers httpx with HTTP 406.

Each unresolved journal reference also gets an **issue check**
(`services/references/venue_check.py`). It parses journal, volume, issue, and page range
from the APA-style raw text, resolves the journal's ISSN on Crossref (exact normalized
title only), fetches that volume's indexed works, and classifies the cited issue:
`found_in_issue`, `pages_occupied` (another article covers the cited pages),
`not_in_issue`, `issue_not_indexed` (only front matter indexed, so inconclusive),
`journal_not_found`, or `lookup_failed`. The result is stored in
`evidence_json.venue_check` and shown on the review screen as evidence, never as a verdict.
Only the journal name, volume and year leave the app.

When the reference carries its own DOI, the crawler first resolves it through doi.org
content negotiation (`DoiRegistryService`), which answers for every registration agency —
so DataCite DOIs such as arXiv's `10.48550/...`, invisible to Crossref verification, still
resolve. The registered record becomes the candidate only if its title, year and first author
agree with the citation. Otherwise `evidence_json.doi_resolution` records `not_registered`
(the DOI exists at no agency) or a resolved record that disagrees, both shown to the
supervisor as evidence.

A title match is accepted as the cited work only when its year (±1) and first author do not
contradict the citation (`identity_check` in `submission_crawler.py`); a missing field on
either side is "cannot tell" and does not disqualify. This is what stops a 2025 repost of a
2017 paper, or a reply titled "Is Attention All You Need?", from being taken as the source.
For an accepted candidate the crawler resolves a lawful full-text PDF through
`prefer_full_text_pdf`: publisher OA, Unpaywall, then (for a work Unpaywall confirms is OA)
the publisher landing page's `citation_pdf_url`, then CORE when keyed. Paywalled works get
no PDF.

**Second Brain staging.** `POST /api/submissions/{id}/references/{reference_id}/second-brain`
(supervisor or admin with view access) downloads that PDF, refuses anything that is not
`%PDF` or exceeds 60 MB, and writes `<uuid>.pdf` plus a `<uuid>.json` manifest (DOI, title,
cited-as text, source URL, licence, sha256, approver, timestamp) to
`SECOND_BRAIN_STAGING_DIR` (default `storage/second-brain-staging`). One
`second_brain_staging` row per DOI (migration 039) and an `audit_events` row record the
approval. VERILEARN still never writes into the vault: importing staged files is the vault's
own `vault_manager.py` step, which also owns the later `imported` / `rejected` states
(`services/second_brain/staging.py`; the review screen shows an "Add to Second Brain"
button on matched candidates with an open-access copy).

The vault side is `vault_manager.py import-staged <staging dir>` in the second-brain repo. It
writes `<id>.result.json` beside each manifest (`imported`, `rejected`, or retryable
`failed`); it never connects to this database. `sync_import_results` copies those files onto
`second_brain_staging` (migration 040: `import_result_json`, `import_checked_at`) each time a
review detail is read, writing an audit event when a paper becomes `imported` or `rejected`.
A `failed` result is shown but leaves the row `staged`, since the vault retries it.

**Second Brain management page** (`/second-brain`, admin and supervisor; plan in
`docs/second-brain-management-plan.md`, phase 1 built). `GET /api/second-brain/papers`
returns the provenance ledger (`services/second_brain/ledger.py`): every
`second_brain_staging` row merged with the vault's own paper notes, matched by DOI or by the
`paper_note` the import reported. A vault note with no staging row is `pre_existing` with
review `not_recorded`. `POST /api/second-brain/uploads` stages a hand-picked PDF
(`stage_uploaded_pdf`: `%PDF`, 60 MB cap, dedupe by DOI and sha256) with
`source_kind = manual_upload`, `review_kind = human_upload`. Migration 041 makes DOI,
submission, reference and source URL optional and adds `source_kind`, `review_kind`,
`original_filename`, `year`; migration 042 adds the sidebar item.

Phase 2: `POST /api/second-brain/runs` (`{command}`), `GET /api/second-brain/runs`,
`GET /api/second-brain/runs/{id}`. `services/second_brain/vault_cli.py` runs the vault's
`vault_manager.py` with the vault's own interpreter (`SECOND_BRAIN_PYTHON`, default
`<vault>/.venv/bin/python`), a fixed argv per command, a minimal environment (PATH, HOME;
none of this server's secrets) and a timeout (`VAULT_IMPORT_TIMEOUT_SECONDS` 3600,
`VAULT_TOOL_TIMEOUT_SECONDS` 600). Supervisors may run `import-staged`; `audit`, `validate`
and `sync` are admin-only. Each run is a `vault_tool_runs` row (migration 043; a partial
unique index allows one queued/running run at a time) plus an audit event, executed as a
background task on its own connection; an import then syncs `result.json` files into the
ledger. Runs left in flight by a restart are failed at startup
(`recover_interrupted_vault_runs`).

Phase 3: every newly staged paper (crawl approval or upload) gets an advisory AI metadata
check as a background task (`services/second_brain/ai_check.py`, migration 044:
`ai_check_status` `pending` | `consistent` | `uncertain` | `mismatch` | `unavailable`,
`ai_check_json`, `ai_checked_at`). It reads the first three pages' text with pypdfium2
(installed with Docling) and asks the configured CLI provider, through
`run_provider_prompt` (cached), whether the claimed title / DOI / year appear. Only the
claimed metadata and the PDF's first pages are sent. No ready provider, no text layer, or
malformed output is `unavailable`, never a pass. `POST /api/second-brain/staging/{id}/ai-check`
re-runs it. A staged paper with `mismatch` counts as needing attention; nothing is imported or
rejected on the AI's verdict.

AI paper search, phase 1 (`docs/ai-crawler-plan.md`): `POST /api/second-brain/crawl-jobs`
(`{topic, keywords?, year_from?, year_to?}`, supervisors and admins), `GET
/api/second-brain/crawl-jobs`, `GET /api/second-brain/crawl-jobs/{id}` (job plus ranked
candidates). `services/second_brain/paper_crawl/`: `planner.py` asks the CLI provider for
3-6 keyword queries (topic and keywords only; falls back to the topic itself), `search.py`
fans them out to OpenAlex, Semantic Scholar and arXiv, dedupes by DOI or title, filters
years and looks up a legal open-access copy (`prefer_full_text_pdf`), `screener.py` ranks
each candidate `high` | `medium` | `low` | `off_topic` with a reason from title, abstract,
venue and year in batches of 20 (a failed batch stays unranked), and `jobs.py` runs the job
as a background task with restart recovery (`recover_interrupted_crawl_jobs`). Migration
045 adds `paper_crawl_jobs` (one in-flight job per user) and `paper_crawl_candidates`
(`decision` defaults to `pending`). The planner may also propose up to five exclude
terms; a candidate whose title contains one as a whole word is dropped before ranking
and the count is recorded in `query_plan_json.excluded_count`.

Phases 2-3: `POST /api/second-brain/crawl-jobs/{id}/decisions` (`{approve, reject}`)
records a person's decisions; approving a candidate with no open-access copy records
`skipped_no_oa` instead. `POST /api/second-brain/crawl-jobs/{id}/stage` (at most 25
approved papers) sets the job to `staging` and a background task
(`paper_crawl/stage.py`) downloads each approved copy through `staging._download_pdf`
(`%PDF` check, 60 MB cap) and `_write_staged_paper` with `source_kind = ai_crawl`,
`review_kind = human_approval` and the job, topic and AI reason in the manifest; a
paper already staged by DOI is linked, not fetched again; a failed download marks the
candidate `failed` with the reason, and each new staging row gets the advisory metadata
check. Migration 046 adds `ai_crawl`, `second_brain_staging.crawl_candidate_id`,
`paper_crawl_candidates.staging_id` / `error`, and the `staging` job status
(`recover_interrupted_staging` releases it after a restart). Ingestion stays the manual
`import-staged` vault run. The Second Brain page's "Find papers" panel
(`components/second-brain/PaperSearchPanel.tsx`, `api/paperCrawl.ts`) drives the whole
flow and hides `low` / `off_topic` results by default.

`run_provider_prompt` accepts an optional `validate` callable: an answer that fails it
is never cached, and a cached answer that fails it is a miss that the next valid answer
overwrites. The paper-crawl planner and screener, reference plausibility, claim evidence
and the Second Brain metadata check all pass their Pydantic parser; council answers are
free text and pass none.

The frontend lazy-loads every workspace page and the Markdown/diagram renderer
(`React.lazy` in `App.tsx`), so the entry chunk no longer carries Mermaid, KaTeX or
Cytoscape. `.github/workflows/ci.yml` runs backend tests against a Postgres service and
frontend lint and build on every pull request.

`reference_crawl_recommendations` stores the candidate (or the explicit absence of one)
alongside its source and similarity score. Supervisors see these suggestions in the review
record before deciding whether to add a source to the project evidence library. The Second
Brain vault remains externally owned and is never written automatically.

Non-negotiable crawler rules:

- Every crawled record stores its originating `source_db` so supervisors can weigh source
  authority and cross-source conflicts stay visible.
- A missing API key disables that one source; it never fails the whole verification run.
- Paywalled or unresolvable sources are marked unavailable and review-worthy, never guessed.
- **Sci-Hub or any access-bypass source must not be integrated.** Google Scholar goes
  through the licensed search API only — never direct scraping.
- The crawler supports verification and supervisor evidence gathering. It does not decide.

### 3. Rubric Scoring Engine (AI Pre-Scoring)

`backend/app/services/scoring/routing.py` → `POST /api/submissions/{id}/score`.
Tables: `rubric_scores`, `risk_assessments`.

Score 0–20, four criteria at 0–5 each: existence, credibility, relevance, accuracy.
Migration 016 enforces that `total_score` equals the sum of the four criteria.

It is a **pre-score**: it prioritizes and explains review work and a supervisor can override
it. It is never the final academic mark.

**Supervisor overrides** (`rubric_score_overrides`, migration 033;
`services/review/overrides.py`; `POST /api/review-queue/{id}/rubric-override`) record a
correction **beside** the engine's score, never over it. Two reasons: prior analysis records
are never overwritten, and the gap between the engine's score and the expert's is the only
signal that makes rubric weights improvable. A reason is required — a correction nobody
explained is not auditable, and the record may be read in an appeal. Overrides accumulate;
a later one does not erase an earlier one.

An override **deliberately does not re-run routing.** Re-deriving a risk band from a
correction would let it quietly auto-approve a draft, and auto-approval must never widen
through a side door. Only supervisors may record one.

Relevance uses the latest stored claim-evidence analysis when available and falls back to
citation/reference coverage when claim analysis has not run.

### 4. Decision Routing

`services/scoring/evaluation.py` and `app/scripts/evaluate_routing.py` provide a
read-only, offline threshold evaluation for de-identified, independently
adjudicated cases. It reports candidate auto-approvals, human review volume,
and disagreements, while counting unjudged cases separately. The tool does
not read the project database or change routing settings. The collection and
validation gates are documented in `docs/evaluation-roadmap.md`.

| Total | Risk | Routing |
| ---: | --- | --- |
| 0–8 | High | HITL review, prioritized |
| 9–14 | Medium | HITL review |
| 15–20 | Low | Auto-approve **only** if confidence is high |

Low risk with low confidence, and any conflict between verification, model, or rubric
signals, routes to review.

**Thresholds are configuration, and their provenance is recorded.**
`settings.high_confidence_threshold` (default `0.82`) and
`settings.high_coverage_threshold` (default `0.85`) are read at call time, so a change
applies to the next decision rather than the next restart. Both plan documents list the
confidence threshold as an open decision; these are defaults, not a settled answer.

The threshold in force is written to `risk_assessments.high_confidence_threshold`
(migration 032). Without it, a row saying `low risk, auto_approved` could not be
reconstructed once the setting moved. Rows written before the column existed keep `NULL`
and are **not** backfilled — inventing provenance for a past decision would be worse than
admitting it is unknown.

Configurability cannot widen autonomous approval for flagged cases: a review-worthy
uncertainty flag routes to a person whatever the threshold says.

`NoReferencesToScoreError` distinguishes "parsed but zero references" (→ `409`, check the
parsing output) from a genuinely missing submission (→ `404`).

### 5. Human-in-the-Loop Layer

`backend/app/services/review/queue.py`, `backend/app/services/review/comments.py`; routes
`GET /api/review-queue`, `GET /api/review-queue/{id}`,
`POST /api/review-queue/{id}/decision`, `GET|POST /api/review-queue/{id}/comments`.
Tables: `review_queue_items`, `expert_decisions`, `reference_review_verdicts`,
`review_comments`.
`POST /api/review-queue/{id}/decision` accepts an optional `reference_verdicts` array.

A supervisor's queue covers both relationships they can hold: cases they decide as main
supervisor, and cases they advise on as co-supervisor. Each row carries `viewer_role`
(`main` | `co` | `null` for an examiner), decided cases sort after their own, and the screen
withholds decision controls from an adviser rather than offering a button the API refuses.

**Advisory comments** (`review_comments`, migration 034) are a co-supervisor's only route
into the record under the main-decides model. They carry no academic authority: no status
change, no routing effect, no override path. `author_role` is frozen at write time, because
assignments change and a later reader must still be able to tell the deciding supervisor's
own reasoning from an adviser's input. Examiners can read a queue item but not comment on
one — a comment thread between examiner and supervisor is a workflow nobody has designed.

Decisions: approve, reject, revision required. Comments are **required** for reject and
revision-required. Every decision updates submission and queue status and writes an audit
event. Review detail returns parsed evidence, verification results, rubric score, risk
assessment, and prior decisions together, so the reviewer sees the claim beside its evidence.

**Per-reference verdicts** (`reference_review_verdicts`, migration 031) record what the
supervisor made of each automated reference assertion — `agree`, `disagree`, or `unsure`,
with an optional note. This is the only place the system learns whether a flag was right:
the AI asserts per reference while the decision is per submission, so without these rows the
two can never be compared.

Rules the table enforces and the services rely on:

- **Optional.** A supervisor may decide without triaging a whole bibliography; review time is
  itself a success metric.
- **Absence is not agreement.** There is no default verdict. A reference with no row was not
  confirmed by a human, and any metric built on this table must treat it that way.
- **Insert-only**, scoped to one `expert_decision_id`. A later decision writes new rows.
- The judged `reference_verification_id`, `assessed_source`, and `assessed_status` are frozen
  onto the row, so "what did the supervisor respond to" stays answerable after later runs add
  more verification rows.
- A verdict naming a reference outside the reviewed draft is **refused** (`422`), not skipped
  — a silently dropped verdict would leave the supervisor believing they recorded one.

The supervisor records them inline on each reference in `ReviewDetailPanel`, and they are
returned on every read of a decision.

**The evidence packet** (`services/review/evidence_packet.py`;
`GET /api/submissions/{id}/evidence-packet`) is the whole record for a
submission's current version in one readable document: metadata, every reference
with its Crossref result and fabrication assessment, the rubric with its written
explanations and any supervisor correction, the risk assessment and the threshold
in force, every decision with its per-reference verdicts, and the audit trail.
Academic judgements get appealed, and an appeal needs the record in a form a
person can read rather than a database a developer has to query.

It is an **export of stored rows only** — nothing is recomputed, so the packet
always shows the evidence the decision was actually made on. Anything never
recorded appears as an explicit absence ("this version was never scored") rather
than being filled in. Decisions are submission-wide while the analysis is
version-scoped, so each decision carries the version number it judged; without
that, a decision on v2 reads as though it judged v4.

**Check coverage** (`services/review/coverage.py`) is returned on every review
detail and drives a banner naming the checks that did **not** run on this draft —
unconfirmed references with no fabrication assessment, an AI provider that is off
or unrunnable, a detached vault.

`ai_provider_state` is three values, not a boolean, because the administrator's
choice and the host's capability are different problems with different owners:

| State | Meaning |
| --- | --- |
| `ready` | enabled in admin settings, and the Claude CLI binary resolves on this host |
| `disabled` | switched off deliberately — nothing is broken |
| `unavailable` | switched on, but the binary is missing: a deployment fault |

`ai_cli.cli_binary_available()` is the probe — a path/PATH resolution check, not a
live call, because this runs on every review page load. A `False` is conclusive;
a `True` is not a guarantee the CLI is signed in, so a failed assessment is still
recorded as a check that did not run.

`fabrication_check_missing_count` is deliberately **historical**, counted from the
verification rows rather than from the current provider state. Turning the
provider back on must not silently clear the warning from drafts that were
analysed while it was off. The property that an unrun check stays visible has
always held in the data and was invisible on the one screen where the academic
judgement is made.

**Reference triage order.** `ReviewDetailPanel` orders references by what most
needs a person — likely fabricated, then metadata conflicts, then unchecked, then
uncertain, then confirmed — with bibliography order one click away and the
bibliography index shown on every row. The list is no longer truncated: it
previously rendered `references.slice(0, 6)`, which silently capped how much of a
bibliography could be judged at all.

The supervisor Evidence Workspace is a read-only, version-scoped view over existing records:
`GET /api/supervisors/{supervisor_id}/submissions/{submission_id}/evidence-workspace`.
`backend/app/services/supervisors/evidence_workspace.py` derives claim → citation → reference →
latest-verification relationships without writing a separate vault or calling an external AI.
The query requires the submission's assigned `supervisor_id` to match the route scope.

**`404` and `409` mean different things here, deliberately.** `404` is this API's
unauthorized answer — it never confirms that a record the caller may not see exists. So it
cannot also mean "nothing to show yet", or a supervisor could not tell a permissions problem
from a draft awaiting analysis, and only one of those is something they can act on. Once
access is established, an unanalysed current version returns `409` with an actionable
message. The evidence-workspace route re-checks assignment before choosing between them, so
the `409` is only ever shown to someone already entitled to see the submission. The
knowledge-graph route behaves the same way. This is tenancy filtering, not complete
authorization because this older Evidence Workspace route does not yet validate the signed
session. The knowledge-graph route below does validate it.

The project-native second brain is implemented in
`backend/app/services/second_brain/{graph,access}.py` and exposed through authenticated route
`GET /api/submissions/{submission_id}/knowledge-graph`. It derives a current-version graph
with thesis, version, claim, citation, reference, and latest-verification nodes. Edges preserve
only relationships stored by parsing and claim evidence; the service never guesses missing
links, calls an external model, or changes scoring. Access is student-own, supervisor-assigned,
or examiner-routed. Coordinators and admins remain excluded from thesis text graphs until an
explicit institutional access policy exists.

### The Second Brain is an external vault

The Second Brain is an Obsidian research vault owned by a separate repository, read in place
from `SECOND_BRAIN_VAULT_DIR`. VERILEARN never writes it. Ingestion, PDF conversion,
synthesis, and auditing are performed by that vault's own `vault_manager.py` CLI and the
Claude Code CLI that drives it, so there is exactly one copy of the catalogue and no
ingestion state in this database to drift from it.

`services/second_brain/vault.py` reads two layers, because grounding needs both:

- **Paper notes** (`vault/wiki/Papers/*.md`) supply metadata from YAML frontmatter: title,
  authors, year, DOI, citation key, and the `review_status` and `evidence_strength` that say
  how much a human has actually checked.
- **Source markdown** (the note's `source_md`) supplies the converted full text. Excerpts
  come from here, because a note's synthesis is often still a stub while the source is
  complete.

`source_md` is authored data, not a trusted path: it is resolved and refused if it escapes
the vault root or is a symlink. Reference-list paragraphs are filtered out before scoring —
a bibliography shares nearly every term with the claim citing it, so unfiltered it dominates
retrieval and returns a citation string where evidence was wanted.

**A relevance floor guards what counts as evidence.** `settings.vault_min_relevance`
(default `0.6`) is the minimum share of a claim's terms a paragraph must contain. Without
it, retrieval returned its top three paragraphs however weak the match, so an off-domain
corpus produced confident-looking evidence panels of unrelated papers — a real run against a
cybersecurity vault returned 27 excerpts for a thesis about citation integrity, every one
scoring between 0.167 and 0.5. Like the routing threshold, 0.6 is a starting value that
needs outcome data before anyone can call it correct.

An **exact DOI match bypasses the floor**: that is an identity match on the cited paper, not
a lexical guess, and finding the cited work is what a reader does first. It does not bypass
the requirement for *some* overlap, though — when a claim shares no wording with any passage
of the paper it cites, the honest answer is that the paper is right and no passage bears on
the claim.

**An empty result now has two meanings, and they are reported separately.**
`grounding.grounding_available()` distinguishes them, and claim analysis records
`vault_not_attached` (nothing was searched) or `no_grounding_evidence_found` (searched, and
this corpus holds nothing bearing on the claims). Collapsing both into silence would let
"we could not check" pass as "we checked and found nothing".

Retrieval is index-first. Paragraphs and their term sets are parsed once per source file and
cached on path plus mtime; a query is then set intersections only. Without that, a
374-claim thesis re-read and re-tokenised the whole corpus per claim.

Provenance travels with every excerpt. `review_status` and `evidence_strength` reach the
stored evidence JSON and the supervisor UI, so an AI-generated, low-strength note is not
presented as settled evidence. `GET /api/research-library/vault` reports whether the vault
is attached and how many notes a human has reviewed, because a detached vault otherwise
looks identical to a submission with nothing wrong.

Migration 030 dropped `research_library_papers`, `research_library_sources`,
`research_library_reference_links`, and `research_library_content_versions`, along with the
admin ingestion routes and UI they served.

Authenticated admins and supervisors list safe shared-library metadata through
`GET /api/research-library/papers`. The catalogue includes bibliographic metadata, OA/license,
review and content status, source count, and linked-reference count. It omits filesystem paths,
extracted text, audit actors, and cross-student thesis details. Other roles receive `403`.

### 6. Data Management and Storage Layer

PostgreSQL, raw SQL via `psycopg`, parameterized queries only. **No ORM.** Migrations are
explicit SQL in `backend/app/db/migrations/`, applied by `backend/app/db/migrate.py` and
tracked in `schema_migrations`. Migrations are immutable once applied — add a new file,
never edit an applied one.

Live tables (29 plus `schema_migrations`):

| Diagram store | Tables |
| --- | --- |
| Thesis Repository | `submissions`, `thesis_versions` |
| Reference Database (Crawled and Verified) | `document_references`, `reference_verifications`, `reference_crawler_papers`, `reference_crawl_recommendations`, `crossref_lookup_cache` |
| Evaluation Records | `parsed_documents`, `citations`, `claim_analysis_runs`, `claims`, `claim_evidence_results`, `rubric_scores`, `rubric_score_overrides`, `risk_assessments` |
| Expert Decision Log | `review_queue_items`, `expert_decisions`, `reference_review_verdicts`, `review_comments` |
| Audit Trail | `audit_events` |
| Access | `users`, `student_supervisor_assignments` |
| AI configuration | `ai_provider_settings`, `ai_response_cache`, `council_deliberations` |
| Feedback | `student_feedback` |
| Application navigation | `navigation_items` |
| Learning policy audit | `learning_policy_applications` |
| Second Brain hand-off | `second_brain_staging` |

**Naming divergence to know about:** the plan docs say `references` and
`reference_lookup_cache`; the database actually has `document_references` and
`crossref_lookup_cache`. The code uses the real names. See the divergence section in
`docs/database-plan.md`.

Advanced full-text semantic entailment, domain-specific factual databases, and model-based argument
quality evaluation remain future improvements. The current local heuristics intentionally
prefer uncertainty and human review over unsupported factual conclusions.

### 6.1 Cross-Version Comparison (Inattention Detection)

`backend/app/services/versions/{comparison,matching}.py`; route
`GET /api/submissions/{id}/version-comparison`. **No tables** — derived on read
from the version ledger, the stored analyses, and `student_feedback`.

The framework's title promises "AI Hallucination **vs** Student Inattention".
Hallucination is a property of one draft; inattention is a property of a
*sequence*: the student was told about a problem and the next version still has
it. That distinction is what this layer implements.

**Operational definition.** A persisting issue is one that was flagged on an
earlier version, was covered by feedback the student received between the two
uploads, and is still flagged on the current version. All three are stored
records, so the signal is auditable rather than inferred by a model.
`persisting_after_feedback_count` is zero when no feedback reached the student,
however many issues persisted — they cannot have ignored advice they were never
given. `persisting_count` still reports them, so nothing is hidden.

**Matching across an edit** (`matching.py`) is strongest-evidence-first: DOI,
then title and year, then title alone, with titles under four words refused as
too collision-prone. Each pair carries the `match_basis` it was matched on, so a
weak match can be discounted rather than read as certain. Anything unmatched is
reported as `removed` or `added_*`, never guessed at.

**Nothing is stored**, for the same reason `lib/submissionFlow.ts` stores
nothing: a persisted `inattention_score` column would be a second copy of a truth
that already exists, free to drift from the records the audit trail is built on.

**Observation, never accusation.** `AGENTS.md` requires that feedback not imply
the AI has final academic authority. "Flagged in v2 and unchanged in v3" is
something a supervisor can interpret; "you ignored this" is a judgement the
system is not entitled to make, and nothing in this layer produces it. The
student sees the same comparison as the supervisor, framed as their own progress
(`VersionComparisonPanel`, `audience="student" | "supervisor"`).

### 7. Feedback and Learning Layer

`backend/app/services/feedback/student.py`, `backend/app/services/supervisors/dashboard.py`;
routes `GET /api/students/{id}/feedback`, `GET /api/supervisors/{id}/dashboard`.
Table: `student_feedback`.

Feedback is generated when a supervisor records a decision, and states explicitly that
automated checks support review rather than replacing academic judgement.

The learning loop from the diagram feeds back into exactly two places — crawler source
priority and rubric scoring weights. It may adjust prioritization and scoring. **It must
never widen autonomous approval** for high-risk or low-confidence cases.

**Agreement and calibration** (`services/supervisors/dashboard.py`) are computed from the
per-reference verdicts and from `overrides_routing`:

| Metric | Answers |
| --- | --- |
| `reference_verdict_totals` | how much automated checking a human has confirmed, and how much is **unjudged** |
| `reference_check_accuracy` | agreement grouped by what the check said — precision on `likely_fabricated`, false-negative signal on `likely_genuine` |
| `routing_calibration` | whether the confidence figure predicts anything, by confidence band |

Three rules these figures follow, because a misleading metric here is worse than none:

- **`unjudged` is reported, never folded in.** A reference nobody judged is not one the
  supervisor agreed with.
- **`unsure` is excluded from the denominator**, not counted against the check: "not settled"
  is not "wrong".
- **A rate over an empty denominator is `null`**, not `0` or `1`, and the UI leads with counts
  so a handful of verdicts cannot read as a settled percentage. Empty confidence bands are
  still shown, so thin evidence stays visible.

The dashboard also exposes an expert-decision dataset with student names/emails omitted. The
safe MVP learning loop uses prior decisions only to increase the priority of future cases
that already require human review. `services/learning/policy.py` applies versioned policy
`priority-v1` after at least three decisions when reject/revision outcomes reach two-thirds;
`learning_policy_applications` records the evidence cutoff, counts, rate, and original/applied
priority for every scoring run. It cannot change rubric scores, risk bands, confidence,
uncertainty escalation, or auto-approval eligibility. Model retraining, crawler weighting,
rubric-weight tuning, and inattention pattern detection remain deferred.

## Data Flow Key

From the diagram legend. Keep these distinguishable in code, status values, and audit events.

| Flow | Meaning |
| --- | --- |
| Primary | Input → analysis → scoring → routing → storage |
| External API call | Crawler → academic databases |
| Auto-approval | Routing → storage, low risk + high confidence, decision logged |
| Risk / escalation | Routing → HITL, medium/high risk, low confidence, or conflict |
| Revision | HITL → student feedback |
| Feedback / learning loop | Layer 7 → crawler and rubric engine |

## Frontend Architecture

The supervisor workspace now puts its routed queue immediately before the open case's
evidence and decision controls. Assigned submissions follow as a browsing list, and
supervisor analytics sit in a disclosure section below the review workflow. This keeps
the academic decision and its supporting evidence adjacent while preserving access to
the broader roster.

The student workspace scopes its visual treatment in `pages/student.css`. It keeps the
submission list and next action prominent, presents the latest status as an evidence
summary, and groups supervisor feedback into issues and revision guidance. The shared
`workspace.css` separates navigation from working evidence with a dark ink rail and
light paper surfaces; it does not change API contracts or routing behavior.

`ThesisKnowledgeGraphPanel` renders selected graph nodes in a compact evidence inspector:
the review state, plain-language explanation, key metadata, and connected evidence lead;
technical metadata and record IDs remain available in a disclosure section for audit use.
`VerificationEvidenceSummary` on the supervisor review screen labels Crossref outcomes
in plain language and explicitly explains that a missing database record is not proof
of fabrication. Match confidence remains visible beside the source and match features.

```text
frontend/src/
  App.tsx          session state, API handlers, shell, markdown modal
  pages/           Login, Dashboard, Student, Supervisor, Admin, Examiner, Coordinator
  components/      PageHeader, EmptyState, StatTile, RiskBadge, WorkflowSteps,
                   Modal, FlowRail, VerificationEvidenceSummary, ReviewQueueList,
                   ReviewDetailPanel, SupervisorDashboardPanel,
                   EvidenceWorkspacePanel, second-brain/ThesisKnowledgeGraphPanel
  components/student/  SubmissionsTable, SubmissionTimeline, NewSubmissionModal,
                   CurrentSubmissionCard, StudentDetailsPanel,
                   StudentFeedbackPanel, SubmissionStatusSummary,
                   AssignedSupervisorPanel
  api/             typed fetch wrappers per backend domain
  hooks/  types/  constants/  lib/
```

### Student submission ledger and cycle state

`lib/submissionFlow.ts` derives a submission's position in the AI Learning Cycle. It
stores nothing: stage comes from `submissions.status`, the revision count from the
`thesis_versions` ledger (`versions - 1`), and the review-round count from
`student_feedback` rows for that submission. There is deliberately no `stage` or
`revision_count` column — a second copy of that truth would drift from the records the
audit trail is built on.

- `buildSubmissionFlows()` returns one `SubmissionFlow` per submission: stage, version
  and revision counts, review rounds, next action, and a merged timeline of student
  uploads and supervisor decisions in the order they happened.
- `StudentPage` renders that as a table (one row per thesis), a four-step rail for the
  selected submission, and a revision history. Creating a submission happens in
  `NewSubmissionModal`, not inline on the page.
- `FlowRail` is shared: the supervisor's assigned-submission list draws the same rail and
  the same revision count, so both roles describe a draft's position with one vocabulary.
  Feedback is a per-student query and is not loaded on the supervisor screen, so the
  supervisor's rail reports stage and revisions only.

`GET /api/students/{id}/feedback` is loaded once at student sign-in — it returns every
submission's feedback, which is what populates the per-row review-round counts.

The application shell includes a responsive collapsible sidebar, top navbar, branded
VERILEARN logo, main content region, and footer. Sidebar records are loaded from
`navigation_items` through `GET /api/navigation/items`; the browser URL is synchronized
with each stored route. Admins manage labels, paths, page keys, roles, permissions, order,
and visibility at `/admin/menus` through `POST/PUT /api/navigation/items`. Page keys remain
an allow-listed frontend mapping: database content selects an implemented screen but never
injects executable frontend code.

Rules: workflow screens over marketing pages; supervisor views dense and scan-friendly;
every screen shows loading, empty, error, and success states; **uncertainty is displayed,
never hidden**; the flagged citation sits beside its verification evidence.

`workspace.css`, loaded after `index.css`, carries the current visual system documented in
`docs/frontend-design.md`: pale blue canvas, navy text, blue actions, system UI typography,
and a restrained editorial serif on sign-in. `index.css` retains the legacy layout and
Bootstrap-style class vocabulary that older markup still uses. New components use Tailwind
utilities against the CSS variables (`var(--surface)`, `var(--line)`, `var(--signal)`), as
in `PageHeader`, `StatTile`, `SubmissionsTable`. The remaining `btn`/`card`/`row g-*`
classes are the older layer, not a pattern to copy.

`NavigationIcon` supplies labelled navigation with decorative SVG icons. Mobile navigation
closes on selection, Escape, or its scrim; hidden navigation is removed from keyboard access.
`WorkflowSteps` shares responsive numbered progress cards across student and dashboard views.
The sign-in screen includes role selection, a password visibility toggle, and a collapsible
six-stage learning-cycle explanation. Review titles are keyboard-operable buttons.

## Cross-Cutting Rules

- Never overwrite a thesis version or prior analysis; create a new record.
- Every analysis output traces to one thesis version.
- Cache external lookups — API economy and auditability both.
- Uncertain, missing, low-confidence, or conflicting results are review-worthy. Never
  silently discard them.
- Audit every meaningful action: upload, parse, verify, route, decide.
- Never send full thesis content to external services without explicit design and
  documentation. Never log full thesis text.
- Parameterized SQL only. No string concatenation into queries.

## Commands

```bash
# backend/
uv sync && uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload
uv run pytest

# frontend/
npm install && npm run dev
npm run build && npm run lint
```

Default DB: `postgresql://root@localhost:5432/verilearn` (override `DATABASE_URL`).
API docs: `/api/docs`. Health: `GET /api/health`.

## Running the stack

Both tiers run directly on the host. There is deliberately no container runtime: AI
verification shells out to the local Claude Code CLI, which needs a signed-in session on the
machine running the backend, so containerising the backend would disable the feature.

Prerequisites: PostgreSQL 15+, Python 3.12 with `uv`, Node.js, and — for AI verification —
Claude Code installed and signed in.

```bash
createdb verilearn                                  # once
cd backend && uv sync && uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload                # :8000

cd frontend && npm install && npm run dev           # :5173, proxies /api to :8000
```

Docling is not installed by default (it pulls Torch — large and platform-sensitive). PDF and
DOCX conversion records a failure and can be regenerated after
`uv sync --extra document-conversion`. DOCX conversion itself uses the standard `python-docx`
dependency and always works.

Note that `frontend/src/main.tsx` imports `../../bootstrap/assets/css/material-dashboard.css`
from outside `frontend/`, so the frontend cannot be built from a context narrower than the
repository root.

Configuration comes from the process environment, then `.env` at the repository root — see
`.env.example`. `Settings` resolves that path from the source file rather than the working
directory, because the backend is launched with `uv run --directory backend` and its cwd is
one level down. Unknown keys are ignored, so `.env` can also carry values the application
does not model (`POSTGRES_PASSWORD` is consumed by the database, not by the app).

`app/tests/conftest.py` pins environment-dependent settings for the whole suite, so a test
run describes the code rather than whatever the developer has configured locally. Integration
tests use a separate `verilearn_test` database via `TEST_DATABASE_URL`.

## Known Gaps

- Claim-evidence analysis (2.2) uses deterministic extraction plus an optional structured LLM
  assessment; it is not semantic entailment. Relevance scoring falls back to a coverage proxy
  when no claim analysis has run.
- The AI fabrication check needs a ready CLI provider on the backend host. Without one the
  check does not run; `verification_run.py` records `reference_plausibility` in
  `stages_failed` and tells the supervisor to check the unconfirmed sources by hand.
- ACM Digital Library connector not implemented.
- Auth is an MVP demo surface, not production identity management: passwords are seeded, there
  is no registration, password reset, session revocation, or rate limiting. Route
  authorization is now applied across the API (see Layer 1.1), but the identity layer
  underneath it is still a demo.
- No frontend test framework (would require a new dependency).
- The learning loop still reads only `decision_type` counts
  (`services/learning/policy.py`). Per-reference verdicts are now available to it and are
  deliberately not wired in: widening what the loop consumes is a policy decision, not a
  refactor.
- Routing thresholds are configurable (`HIGH_CONFIDENCE_THRESHOLD`, default 0.82;
  `HIGH_COVERAGE_THRESHOLD`, default 0.85) but not yet validated against expert verdicts. The
  confidence threshold is recorded on each risk assessment
  (`risk_assessments.high_confidence_threshold`); the coverage threshold is not.
- Cross-version inattention detection compares only the two most recently analysed
  versions, not the whole history, and matches on reference metadata alone — a student who
  retypes an entry with no DOI and a reworded title will show as removed plus added rather
  than persisting.
- Duplicated `_get_rubric_score` / `_get_risk_assessment` SQL between
  `services/scoring/routing.py` and `services/review/queue.py`.
- `index.css` has not been migrated to Tailwind.
# Research paper second-brain collection

The repository includes an immutable 132-document Markdown corpus at `backend/second_brain_seed/paper_md`. `services/second_brain/markdown_papers.py` recursively indexes it with stable path-derived IDs and de-duplicates re-ingests of the same paper - the corpus holds 132 files but only 113 distinct papers, because several were converted twice under different filename conventions (spelled-out title, truncated underscored title, publisher id). Grouping is by whitespace-normalized content hash plus normalized title and year, where the title is only trusted as a key past eight words so shared journal banners ("Computers & Security", "Review") cannot fuse distinct papers. `app/scripts/dedupe_markdown_papers.py` is the matching one-off cleanup: it reports the losing variants and, with `--apply`, moves them to `storage/second-brain/duplicate-paper-md` rather than deleting them. Authenticated admins and supervisors can browse metadata at `GET /api/research-library/markdown-papers` and read escaped plain-text content at `GET /api/research-library/markdown-papers/{paper_id}`. The dedicated React route `/research-papers` provides search, year filtering, and a read-only viewer. Each paper whose original PDF exists links to it: `GET /api/research-library/markdown-papers/{paper_id}/pdf` serves it inline from `SECOND_BRAIN_PAPER_PDF_DIR` (default `<SECOND_BRAIN_VAULT_DIR>/paper_process/paper_pdf`), matched by mirrored relative path across every deduplicated variant, with spaces/underscores swapped. The listing carries `pdf_available`; currently 110 of 113 papers have one. Runtime-generated second-brain artifacts remain under `backend/storage/second-brain`; the bundled corpus is kept separate from that runtime directory.
