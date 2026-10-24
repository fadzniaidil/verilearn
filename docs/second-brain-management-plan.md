# Second Brain Management Page — Plan

Status: **all three phases built** (2026-10-08). Decisions below were made with the user.

## Goal

One page where admins and supervisors manage what enters the Second Brain vault: upload PDFs,
run import / audit / validate, and see, for every paper, where it came from, who approved it,
whether a human or AI reviewed it, and when each step happened.

## Decisions

| Question | Decision |
| --- | --- |
| Can VERILEARN run vault commands? | **Yes, as a subprocess** of the vault's own `vault_manager.py`. All vault logic stays in the vault repo. `CLAUDE.md` changes from "VERILEARN only reads the vault" to "VERILEARN never writes vault files itself; it may run the vault's own tooling". |
| Who uses the page | Admin and supervisor. |
| Role split | Supervisor: upload, AI check, import staged papers. Admin: everything, including audit, validate, sync. |
| "AI review" | Metadata check only: does the PDF match the claimed DOI / title / year, and is it the paper (not a cover page or a different work)? Advisory; a human still approves. |
| When AI check runs | Automatically when a paper enters staging, once per sha256 (cached). |
| Manual upload | Goes straight to staging; the uploader counts as the human reviewer. |
| Pre-existing 113 papers | Shown from the vault with source "Pre-existing" and review "not recorded". Nothing is invented for them. |
| Long runs (Docling) | Background job with a status, like auto-verification on upload. |

## One path in

Every paper, from any source, enters the vault the same way:

```
AI crawl candidate ──(supervisor "Add to Second Brain")──┐
                                                         ├─> staging dir (PDF + manifest)
Manual PDF upload ─────(uploader = human review)─────────┘        │
                                                                  ├─> AI metadata check (auto)
                                                                  └─> import-staged (vault CLI)
                                                                         └─> <id>.result.json
                                                                                └─> synced to DB
```

This keeps one validation path, which is the reason the vault boundary exists.

## Data model

Migration 041, additive:

- `second_brain_staging` becomes the provenance ledger:
  - `source_kind` `crawl` | `manual_upload` (existing rows backfill to `crawl`).
  - `submission_id`, `reference_id` become nullable (a manual upload has neither).
  - `review_kind` `human_approval` (crawl) | `human_upload` (manual).
  - `ai_check_json`, `ai_check_status` `pending` | `consistent` | `mismatch` | `unavailable`.
  - Manifest gains `source_kind`, `uploaded_by_user_id`, `original_filename`.
- New `vault_tool_runs`: `id`, `command` (`import-staged` | `audit` | `validate` | `sync`),
  `requested_by_user_id`, `status` `queued` | `running` | `succeeded` | `failed`,
  `started_at`, `finished_at`, `exit_code`, `output_tail` (last ~200 lines), `summary_json`.
  Interrupted runs are failed on startup, as `recover_interrupted_runs` already does for
  verification.
- Every action also writes `audit_events`.

Pre-existing papers need no rows: the ledger view left-joins vault papers
(`services/second_brain/markdown_papers.py`) to staging rows by DOI; no match means
"Pre-existing".

## Backend

- `services/second_brain/vault_cli.py`: runs `vault_manager.py <command>` with the vault's
  own interpreter (`<vault>/.venv/bin/python`, configurable as `SECOND_BRAIN_PYTHON`) from
  the vault directory, with a timeout, capturing output. Fixed command allow-list; no user
  text reaches the argument list except the staging path from settings.
- `services/second_brain/staging.py`: `stage_uploaded_pdf` (size limit, `%PDF` check,
  sha256 dedupe, manifest) beside the existing `stage_reference_paper`.
- `services/second_brain/ai_check.py`: extracts the first pages' text, asks the configured
  CLI provider for a structured verdict through `run_provider_prompt` (cached by content
  hash), gated on `RuntimeAIConfig.is_ready`. Only the PDF's first pages and the claimed
  metadata are sent; no student text.
- Routes under `/api/second-brain/` (admin + supervisor, role-checked per action):
  - `GET  /overview`: vault attachment, paper counts, staged counts, last runs.
  - `GET  /papers`: ledger rows with filters (source, review, status, date) and paging.
  - `POST /uploads`: multipart PDF plus title / DOI / year (DOI optional).
  - `POST /staging/{id}/reject`: with a reason (writes a result file the vault skips).
  - `POST /runs`: `{command}`; queues a background run; admin-only for audit / validate / sync.
  - `GET  /runs`, `GET /runs/{id}`: status and output tail.

## Frontend

New page `/second-brain`, sidebar entry for admin and supervisor (`navigation_items`).

1. **Overview strip**: vault attached / detached, papers in vault, staged, needing attention
   (AI mismatch or failed import), last audit result.
2. **Upload**: drop a PDF, optional DOI / title / year; shows the AI check when it returns.
3. **Ledger table** (dense, filterable): title, DOI, source (AI crawl / Upload / Pre-existing),
   reviewed by (human: name / AI: consistent or mismatch / not recorded), status
   (staged / imported / rejected / failed), added at, imported at, linked submission. Row
   expands to manifest, AI check reasoning, import result, audit trail.
4. **Runs panel**: buttons Import staged (supervisor+), Audit / Validate / Sync (admin), and a
   history list with status and expandable output.

## Phases

1. **Ledger and upload**: migration 041, manual upload, ledger API and table, pre-existing
   rows. Useful on its own.
2. **Vault runs**: `vault_cli.py`, `vault_tool_runs`, background jobs, runs panel.
   `CLAUDE.md` / `ARCHITECTURE.md` boundary wording updated in this phase.
3. **AI metadata check**: automatic on staging, shown in upload and ledger.

Each phase ships with tests (service, route authorization matrix, DB-backed ledger query) and
a dated log.

## Risks

- A subprocess run of the vault on the web host means that host must hold the vault checkout
  and its virtualenv, as it already must hold the signed-in Claude CLI.
- Two simultaneous `import-staged` runs could race on the same manifests: allow one active
  vault run at a time (reject a new run while one is `queued` / `running`).
- Docling memory and time on large PDFs: per-run timeout, and the 60 MB upload cap.
- The AI check reads PDF text; a scanned PDF without a text layer gives `unavailable`, not a
  verdict.
